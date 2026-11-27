"""Verifier policy plugin system.

Every module in this package that defines a module-level ``POLICY`` becomes a
verifier page at /verify/<POLICY.id> automatically — no other code changes.

A policy declares, in plain Python:
  * which credential types the verifier accepts,
  * which claims it is allowed to see (data minimisation),
  * optional business rules (e.g. "must be fit for sports").
  * optionally, what to ask a wallet for in a presentation request (OpenID4VP),
    e.g. two credentials at once.

See docs/EXTENDING.md for a walkthrough, and sports_meet.py for a worked example.
"""
import importlib
import pkgutil
from dataclasses import dataclass, field
from typing import Callable

# A rule receives the credentialSubject and returns None (pass) or a failure
# message as (english, nepali).
Rule = Callable[[dict], "tuple[str, str] | None"]


@dataclass(frozen=True)
class VerifierPolicy:
    id: str
    title_en: str
    title_ne: str
    purpose_en: str
    purpose_ne: str
    accepts: tuple[str, ...]                      # credential config_ids
    disclose: dict[str, tuple[str, ...]]          # config_id -> claims shown to the verifier
    rules: tuple[Rule, ...] = field(default_factory=tuple)
    rule_descriptions: tuple[tuple[str, str], ...] = field(default_factory=tuple)
    accent: str = "#0b3d6e"
    order: int = 100
    is_extension_example: bool = False
    # Presentation request (OpenID4VP): alternatives, each a set of credential types that must ALL be
    # presented, e.g. (("KUStudentIDCredential", "KUStudentHealthCredential"),) = ID *and* health card.
    # Empty = any one of `accepts`.
    presentation: tuple[tuple[str, ...], ...] = field(default_factory=tuple)

    @property
    def request_groups(self) -> list[list[str]]:
        return [list(g) for g in self.presentation] or [[t] for t in self.accepts]

    @property
    def requested_claims(self) -> dict[str, list[str]]:
        """Fields the desk will display, per type, sent with the request so the wallet can show them."""
        types = {t for g in self.request_groups for t in g}
        return {t: list(self.disclose.get(t, ())) for t in types}


def require_claim_equals(claim: str, expected: str, msg_en: str, msg_ne: str) -> Rule:
    """Reusable rule factory: credentialSubject[claim] must equal `expected`."""
    def rule(subject: dict):
        return None if str(subject.get(claim, "")).lower() == expected.lower() else (msg_en, msg_ne)
    rule.__name__ = f"require_{claim}_{expected}"
    return rule


def discover() -> dict[str, VerifierPolicy]:
    found: dict[str, VerifierPolicy] = {}
    for mod in pkgutil.iter_modules(__path__):
        module = importlib.import_module(f"{__name__}.{mod.name}")
        policy = getattr(module, "POLICY", None)
        if isinstance(policy, VerifierPolicy):
            if policy.id in found:
                raise ValueError(f"Duplicate verifier policy id: {policy.id}")
            found[policy.id] = policy
    return dict(sorted(found.items(), key=lambda kv: (kv[1].order, kv[0])))
