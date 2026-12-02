"""Contract-driven verification harness for agent-assisted software changes.

The harness checks a change against an *implementation contract*: which paths a
writer may touch, which commands verification may run, and which acceptance
criteria must hold. It produces structured evidence, session handoffs and
independent-review checklists. It does not call any AI model.
"""

__version__ = "0.1.0"
