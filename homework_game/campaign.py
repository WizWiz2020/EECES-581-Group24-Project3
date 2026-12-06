"""Campaign rules for Homework Game.

Programmer: Han Zheng (final release integration, with Codex assistance).
Revision: 2026-12-05, added debt, research, computing and random events.
Preconditions: the controller supplies nonnegative elapsed play time and funds.
Postconditions: campaign state stays serializable without Tkinter dependencies.
Errors: malformed saved fields fall back to defaults and actions can be rejected.
"""

from dataclasses import dataclass, field
import random

STARTING_DEBT = 180
DEBT_TIME = 12 * 60
OFFLINE_CAP = 15 * 60
LOCAL_COST = 35_000
CLOUD_COST = 9_000
CLOUD_SECONDS = 120
COMPUTE_GOAL = 300

# Titles and costs also drive the Research screen, keeping gates visible.
RESEARCH = {
    "methods": ("Study Methods", 30, None, "+50% homework reward"),
    "automation": ("Automation", 90, "methods", "+25% passive income"),
    "hardware": ("Cluster Design", 140, "automation", "Unlock a local AI cluster"),
    "cloud": ("Cloud Systems", 140, "automation", "Unlock rented cloud compute"),
    "models": ("Advanced Models", 240, "automation", "+50% compute output"),
    "lab": ("Research Lab", 300, "models", "Double research earned per second"),
}

EVENTS = {
    "fair": ("A student fair offered you a booth.", (
        ("Take a $35 booking", 35, 0, 0), ("Promote the business (+3 reputation)", 0, 3, 0),
    )),
    "outage": ("A service outage interrupted a client's session.", (
        ("Refund $25 (+2 reputation)", -25, 2, 0), ("Decline the refund (-3 reputation)", 0, -3, 0),
    )),
    "workshop": ("A visiting instructor offered a free workshop.", (
        ("Attend (+15 research)", 0, 0, 15), ("Take a $30 tutoring job", 30, 0, 0),
    )),
}


def saved_number(value, default=0, limit=1e100):
    """Reject bools, nonfinite values, and out-of-range save data."""
    return value if type(value) in (int, float) and 0 <= value <= limit else default


@dataclass
class Campaign:
    debt: float = STARTING_DEBT
    debt_time: float = DEBT_TIME
    debt_cleared: bool = False
    ending: str = ""
    research: float = 0
    nodes: set[str] = field(default_factory=set)
    local_cluster: bool = False
    cloud_time: float = 0
    compute: float = 0
    event: str = ""
    event_time: float = field(default_factory=lambda: random.randint(75, 120))

    @property
    def lost(self):
        return self.ending == "default"

    @property
    def homework_multiplier(self):
        return 1.5 if "methods" in self.nodes else 1

    @property
    def passive_multiplier(self):
        return 1.25 if "automation" in self.nodes else 1

    @property
    def compute_multiplier(self):
        return 1.5 if "models" in self.nodes else 1

    def research_rate(self, has_laptop):
        return (2 if "lab" in self.nodes else 1) if has_laptop else 0

    def can_research(self, key):
        _, price, prerequisite, _ = RESEARCH[key]
        return (not self.lost and key not in self.nodes and self.research >= price
                and (prerequisite is None or prerequisite in self.nodes))

    def unlock(self, key):
        if not self.can_research(key):
            return False
        self.research -= RESEARCH[key][1]
        self.nodes.add(key)
        return True

    def repayment(self, funds, request):
        # Apply a single, capped payment. The controller deducts the same amount from cash.
        if self.lost:
            return 0
        paid = min(funds, self.debt, request)
        self.debt -= paid
        if paid and self.debt <= 0:
            self.debt_cleared = True
        return paid

    def advance(self, seconds, has_laptop):
        """Advance active play and return the chargeable seconds before any default."""
        if self.lost:
            return 0
        if not self.debt_cleared:
            seconds = min(seconds, self.debt_time)
            self.debt_time -= seconds
            if self.debt_time <= 0:
                self.ending = "default"

        # Credit compute only for the fraction of the tick covered by the cloud rental.
        cloud_seconds = min(self.cloud_time, seconds)
        self.cloud_time -= cloud_seconds
        generated = (5 * seconds * self.local_cluster + 3 * cloud_seconds) * self.compute_multiplier
        self.compute = min(COMPUTE_GOAL, self.compute + generated)
        self.research += self.research_rate(has_laptop) * seconds

        # A pending choice pauses the event countdown until the player responds.
        if not self.lost and not self.event:
            self.event_time = max(0, self.event_time - seconds)
            if self.event_time == 0:
                eligible = tuple(key for key in EVENTS if has_laptop or key != "workshop")
                self.event = random.choice(eligible)
        return seconds

    def event_choice(self, index, funds):
        if self.lost or not self.event:
            return None
        _, cash, reputation, points = EVENTS[self.event][1][index]
        if funds + cash < 0:
            return None
        self.event = ""
        self.event_time = random.randint(90, 150)
        self.research += points
        return cash, reputation

    def compute_price(self, source):
        return LOCAL_COST if source == "local" else CLOUD_COST

    def can_buy_compute(self, source, funds):
        unlocked = ("hardware" in self.nodes and not self.local_cluster if source == "local"
                    else "cloud" in self.nodes and self.cloud_time == 0)
        return not self.lost and unlocked and funds >= self.compute_price(source)

    def buy_compute(self, source, funds):
        if not self.can_buy_compute(source, funds):
            return 0
        if source == "local":
            self.local_cluster = True
        else:
            self.cloud_time = CLOUD_SECONDS
        return self.compute_price(source)

    def can_finish(self):
        return (not self.ending and self.debt_cleared and "models" in self.nodes
                and self.compute >= COMPUTE_GOAL)

    def to_dict(self):
        return {
            "debt": self.debt, "debt_time": self.debt_time, "debt_cleared": self.debt_cleared,
            "ending": self.ending, "research": self.research, "nodes": sorted(self.nodes),
            "local_cluster": self.local_cluster, "cloud_time": self.cloud_time,
            "compute": self.compute, "event": self.event, "event_time": self.event_time,
        }

    @classmethod
    def from_dict(cls, data):
        result = cls()
        if not isinstance(data, dict):
            return result
        result.debt = saved_number(data.get("debt"), STARTING_DEBT, STARTING_DEBT)
        result.debt_time = saved_number(data.get("debt_time"), DEBT_TIME, DEBT_TIME)
        result.debt_cleared = result.debt == 0
        ending = data.get("ending")
        if ending == "default" and not result.debt_cleared and result.debt_time == 0:
            result.ending = ending
        result.research = saved_number(data.get("research"))
        nodes = data.get("nodes")
        if isinstance(nodes, list):
            for key, (_, _, prerequisite, _) in RESEARCH.items():
                if key in nodes and (prerequisite is None or prerequisite in result.nodes):
                    result.nodes.add(key)
        result.local_cluster = "hardware" in result.nodes and data.get("local_cluster") is True
        if "cloud" in result.nodes:
            result.cloud_time = saved_number(data.get("cloud_time"), limit=CLOUD_SECONDS)
        result.compute = saved_number(data.get("compute"), limit=COMPUTE_GOAL)
        if ending == "singularity" and result.can_finish():
            result.ending = ending
        pending = data.get("event")
        result.event = pending if isinstance(pending, str) and pending in EVENTS else ""
        result.event_time = saved_number(data.get("event_time"), result.event_time, 150)
        return result
