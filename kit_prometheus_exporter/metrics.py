from prometheus_client import CollectorRegistry
from .campus_plus import ProceduresCollector

registry = CollectorRegistry()
registry.register(ProceduresCollector())
