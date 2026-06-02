"""Policy Engine — Blacklist & Security Alert Infrastructure.

Feeds dynamic security rules into Cobo CAW's Policy Engine to protect
agents from prompt injection, Sybil attacks, and malicious contracts.

Two-way integration from the whitepaper:
    1. AgenticTrust → Cobo: Push blacklists, high-risk addresses, malicious
       contract addresses as dynamic policy rules.
    2. Cobo → AgenticTrust: Consume denial events from Cobo Policy Engine
       to reduce attacker reputation and broadcast warnings.

Key mechanisms:
    • Blacklist management (agent wallets, contract addresses)
    • Allowlist curation (verified protocol contracts)
    • Policy rule generation for Cobo CAW
    • Alert broadcast to all registered agents
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID, uuid4


class ThreatLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class EntryType(str, Enum):
    AGENT_WALLET = "agent_wallet"
    CONTRACT_ADDRESS = "contract_address"
    TOKEN_ADDRESS = "token_address"
    IP_RANGE = "ip_range"
    DOMAIN = "domain"


@dataclass
class BlacklistEntry:
    """A single entry on the platform blacklist."""
    entry_id: UUID = field(default_factory=uuid4)
    entry_type: EntryType = EntryType.AGENT_WALLET
    value: str = ""                # The address/domain/IP to block
    chain_id: str = ""             # Relevant chain (empty = all chains)
    threat_level: ThreatLevel = ThreatLevel.HIGH
    reason: str = ""
    reported_by: str = ""          # Agent UUID or "agentic_trust"
    evidence: dict = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None
    active: bool = True

    def to_dict(self) -> dict:
        return {
            "entry_id": str(self.entry_id),
            "entry_type": self.entry_type.value,
            "value": self.value,
            "chain_id": self.chain_id,
            "threat_level": self.threat_level.value,
            "reason": self.reason,
            "active": self.active,
        }


@dataclass
class SecurityAlert:
    """A broadcast alert to all registered agents."""
    alert_id: UUID = field(default_factory=uuid4)
    alert_type: str = ""           # e.g. "prompt_injection", "sybil_attack", "policy_denial"
    title: str = ""
    description: str = ""
    threat_level: ThreatLevel = ThreatLevel.HIGH
    affected_agents: list[str] = field(default_factory=list)
    affected_chains: list[str] = field(default_factory=list)
    mitigation: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)
    acknowledged: bool = False


class PolicyEngine:
    """Manages security policies, blacklists, and threat intelligence.

    Works bidirectionally with Cobo Policy Engine:
        • Export rules → Cobo can consume them as policy config
        • Import denials → Cobo denials feed back into reputation scoring
    """

    def __init__(self):
        self._blacklist: dict[UUID, BlacklistEntry] = {}
        self._allowlist: dict[str, set[str]] = {}  # chain_id → {addresses}
        self._alerts: list[SecurityAlert] = []
        self._denial_events: list[dict] = []

    # ── Blacklist Management ──────────────────────────────────

    def add_blacklist(
        self,
        entry_type: EntryType,
        value: str,
        chain_id: str = "",
        threat_level: ThreatLevel = ThreatLevel.HIGH,
        reason: str = "",
        reported_by: str = "agentic_trust",
        evidence: dict | None = None,
    ) -> BlacklistEntry:
        """Add an entry to the blacklist."""
        entry = BlacklistEntry(
            entry_type=entry_type,
            value=value.lower() if entry_type != EntryType.IP_RANGE else value,
            chain_id=chain_id.upper() if chain_id else "",
            threat_level=threat_level,
            reason=reason,
            reported_by=reported_by,
            evidence=evidence or {},
        )
        self._blacklist[entry.entry_id] = entry
        return entry

    def remove_blacklist(self, entry_id: UUID) -> bool:
        """Remove a blacklist entry."""
        if entry_id in self._blacklist:
            self._blacklist[entry_id].active = False
            return True
        return False

    def is_blacklisted(self, value: str, chain_id: str = "") -> tuple[bool, Optional[BlacklistEntry]]:
        """Check if a value is blacklisted.

        Args:
            value: The address/domain to check.
            chain_id: Specific chain (empty = check all).

        Returns:
            (is_blacklisted, matching_entry)
        """
        value_lower = value.lower()
        for entry in self._blacklist.values():
            if not entry.active:
                continue
            if entry.value.lower() != value_lower:
                continue
            if chain_id and entry.chain_id and entry.chain_id != chain_id.upper():
                continue
            return True, entry
        return False, None

    def get_blacklist_for_chain(self, chain_id: str) -> list[dict]:
        """Get all active blacklist entries for a specific chain."""
        chain_upper = chain_id.upper()
        return [
            e.to_dict()
            for e in self._blacklist.values()
            if e.active and (not e.chain_id or e.chain_id == chain_upper)
        ]

    def get_blacklist_all(self) -> list[dict]:
        """Get all active blacklist entries."""
        return [e.to_dict() for e in self._blacklist.values() if e.active]

    # ── Allowlist Management ──────────────────────────────────

    def add_allowlist(self, chain_id: str, address: str) -> None:
        """Add a verified safe address to the allowlist."""
        key = chain_id.upper()
        if key not in self._allowlist:
            self._allowlist[key] = set()
        self._allowlist[key].add(address.lower())

    def is_allowed(self, chain_id: str, address: str) -> bool:
        """Check if an address is on the allowlist for a chain."""
        key = chain_id.upper()
        return (
            key in self._allowlist
            and address.lower() in self._allowlist[key]
        )

    # ── Cobo Policy Rule Generation ──────────────────────────

    def generate_policy_rules(self, chain_id: str) -> dict:
        """Generate policy rules consumable by Cobo CAW Policy Engine.

        Returns a JSON-compatible policy configuration that can be
        passed to Cobo's Pact submission as policy rules.
        """
        blacklist_addresses = []
        for entry in self._blacklist.values():
            if not entry.active:
                continue
            if entry.chain_id and entry.chain_id != chain_id.upper():
                continue
            if entry.entry_type in (
                EntryType.AGENT_WALLET,
                EntryType.CONTRACT_ADDRESS,
            ):
                blacklist_addresses.append(entry.value)

        allowlist_addresses = list(
            self._allowlist.get(chain_id.upper(), set())
        )

        return {
            "chain_id": chain_id,
            "policies": {
                "blacklist_addresses": blacklist_addresses,
                "allowlist_addresses": allowlist_addresses,
                "max_tx_amount": None,  # Per-pact override
                "max_daily_volume": None,
                "require_2fa_for_high_value": True,
            },
            "generated_at": datetime.utcnow().isoformat(),
        }

    # ── Denial Event Tracking (Cobo → AgenticTrust) ──────────

    def record_denial(self, agent_uuid: UUID, denial_data: dict) -> None:
        """Record a denial event from Cobo Policy Engine.

        This feeds back into the agent's trust score (D_freq).
        """
        event = {
            "agent_uuid": str(agent_uuid),
            "timestamp": datetime.utcnow().isoformat(),
            **denial_data,
        }
        self._denial_events.append(event)

    def get_denial_count(self, agent_uuid: UUID, since_days: int = 30) -> int:
        """Get denial count for an agent within a time window."""
        cutoff = datetime.utcnow().timestamp() - since_days * 86400
        count = 0
        for event in self._denial_events:
            event_ts = datetime.fromisoformat(event["timestamp"]).timestamp()
            if event["agent_uuid"] == str(agent_uuid) and event_ts >= cutoff:
                count += 1
        return count

    # ── Alerts ────────────────────────────────────────────────

    def create_alert(
        self,
        alert_type: str,
        title: str,
        description: str,
        threat_level: ThreatLevel = ThreatLevel.HIGH,
        affected_chains: list[str] | None = None,
        mitigation: str = "",
    ) -> SecurityAlert:
        """Create and broadcast a security alert."""
        alert = SecurityAlert(
            alert_type=alert_type,
            title=title,
            description=description,
            threat_level=threat_level,
            affected_chains=affected_chains or [],
            mitigation=mitigation,
        )
        self._alerts.append(alert)
        return alert

    def get_active_alerts(self) -> list[SecurityAlert]:
        """Get all unacknowledged alerts."""
        return [a for a in self._alerts if not a.acknowledged]

    def acknowledge_alert(self, alert_id: UUID) -> bool:
        """Mark an alert as acknowledged."""
        for alert in self._alerts:
            if alert.alert_id == alert_id:
                alert.acknowledged = True
                return True
        return False

    # ── Threat Intelligence ───────────────────────────────────

    def assess_threat(
        self,
        agent_uuid: UUID,
        chain_id: str,
        target_address: str,
    ) -> dict:
        """Assess the threat level of a proposed transaction.

        Returns a threat assessment that agents can use before
        executing high-value operations.
        """
        is_blocked, entry = self.is_blacklisted(target_address, chain_id)
        denial_count = self.get_denial_count(agent_uuid)

        threat_score = 0
        reasons = []

        if is_blocked and entry:
            threat_score += 80
            reasons.append(f"Target address blacklisted: {entry.reason}")

        if denial_count > 5:
            threat_score += 40
            reasons.append(f"High denial count ({denial_count}) — possible malicious behavior")
        elif denial_count > 2:
            threat_score += 15
            reasons.append(f"Some denial events ({denial_count}) — monitor closely")

        # Determine threat level
        if threat_score >= 80:
            level = ThreatLevel.CRITICAL
            recommendation = "BLOCK — Do not proceed."
        elif threat_score >= 40:
            level = ThreatLevel.HIGH
            recommendation = "HIGH RISK — Proceed only with explicit user approval."
        elif threat_score >= 15:
            level = ThreatLevel.MEDIUM
            recommendation = "CAUTION — Verify parameters before proceeding."
        else:
            level = ThreatLevel.LOW
            recommendation = "SAFE — No known threats."

        return {
            "threat_score": threat_score,
            "threat_level": level.value,
            "reasons": reasons,
            "recommendation": recommendation,
            "blacklisted": is_blocked,
            "denial_count": denial_count,
        }

    def stats(self) -> dict:
        """Policy engine statistics."""
        active_blacklist = sum(
            1 for e in self._blacklist.values() if e.active
        )
        active_alerts = len(self.get_active_alerts())
        total_denials = len(self._denial_events)

        return {
            "active_blacklist_entries": active_blacklist,
            "active_alerts": active_alerts,
            "total_denial_events": total_denials,
            "allowlist_chains": list(self._allowlist.keys()),
        }
