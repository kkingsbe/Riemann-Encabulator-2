"""Bind versioned guards to the existing scheduler without changing its journals."""
from ..library import require
from ..scheduling.scheduler import Entry, Scheduler
from .kernel import execute
from .rules import Guards, Remedies

# Route, watcher, replace dependent equations. Only adaptive keeps revised plans.
MODES = {
    'fixed': ('fixed', None, False),
    'once': ('no_inherit', None, False),
    'prior': ('adaptive', None, False),
    'direct': ('adaptive', 'off', False),
    'early': ('adaptive', 'all', False),
    'learned': ('adaptive', 'learned', False),
    'learned_once': ('no_inherit', 'learned', False),
    'recover': ('adaptive', 'off', True),
    'recover_once': ('no_inherit', 'off', True),
    'recover_early': ('adaptive', 'all', True),
    'combined': ('adaptive', 'learned', True),
    'combined_once': ('no_inherit', 'learned', True),
    'patched': ('no_inherit', 'off', True),
    'patched_early': ('no_inherit', 'learned', True),
    'fixed_recover': ('fixed', 'off', True),
    'fixed_once': ('fixed', 'off', True),
    'fixed_base': ('fixed', 'off', False),
    'patched_fixed': ('fixed', 'off', True),
    'patched_fixed_early': ('fixed', 'learned', True),
    'early_once': ('no_inherit', 'all', True),
}


class BoundPlan:
    """Short-lived view. Persistent geometry belongs to the original plan."""
    def __init__(self, owner, program):
        self.owner = owner
        self.program = program
        self.key = program.key

    def execute(self, case, coefficient, *, repair, ceiling):
        owner = self.owner
        require(repair, 'unsupported route')
        rules = owner.rules
        guard = rules.current(case['degree']) if owner.mode == 'learned' else (None, None)
        cut = owner.withdraw
        row = cut[1] if cut and cut[0] == owner.events else None
        patch = owner.patch_cut
        omit = patch[1] if patch and patch[0] == owner.events else None
        return execute(self.program, case, coefficient, ceiling=ceiling, mode=owner.mode,
                       recover=owner.recover, guard=guard, rules=rules, cut=row,
                       remedies=owner.remedies if owner.method.startswith('patched') else None,
                       omit=omit)


class Guarded(Scheduler):
    def __init__(self, method='patched_fixed', *, withdraw=None, plan_cut=None, patch_cut=None):
        require(method in MODES, 'unknown approach')
        route, self.mode, self.recover = MODES[method]
        super().__init__(route, -1, plan_cut)
        self.method = method
        self.rules = Guards()
        self.remedies = Remedies()
        self.patch_cut = patch_cut
        self.withdraw = withdraw

    def remember(self, body, mask, cold, parent, cost):
        if parent and self.method in ('fixed_once', 'fixed_base', 'patched_fixed', 'patched_fixed_early'):
            return None
        return super().remember(body, mask, cold, parent, cost)

    def nearest(self, degree, mask, cost):
        entry, score = super().nearest(degree, mask, cost)
        if entry and self.mode:
            entry = Entry(BoundPlan(self, entry.program), entry.anchor, entry.cold, entry.parent)
        return entry, score

    def export(self):
        return dict(version=1, method=self.method, guards=self.rules.export(),
                    remedies=self.remedies.export(), plans=super().export())

    @classmethod
    def load(cls, doc):
        require(set(doc) == {'version', 'method', 'guards', 'remedies', 'plans'} and
                doc['version'] == 1, 'incompatible library')
        obj = cls(doc['method'])
        plans = Scheduler.load(doc['plans'], -1, obj.arm)
        obj.events, obj.feedback, obj.table = plans.events, plans.feedback, plans.table
        obj.rules = Guards.load(doc['guards'])
        obj.remedies = Remedies.load(doc['remedies'])
        return obj
