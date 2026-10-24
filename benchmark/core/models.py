from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class RunConfig:
    testcase: str | None = None
    mode: str = 'run'
    compiler: str | None = None
    optimization: str | None = None
    ghidra_version: str | None = None
    ghidra_home: str | None = None
    extra_flags: list[str] = field(default_factory=list)
    analysis_mode: str = 'baseline+project'
    notes: str = ''
    timeout: int | None = None
    k: int = 8
    budget: int = 200
    output: str | None = None
    expect_reference: bool = False
    profile: str | None = None


@dataclass
class FailureInfo:
    category: str
    message: str
    command: list[str] | None = None
    stdout: str | None = None
    stderr: str | None = None


class BenchmarkError(Exception):
    def __init__(self, category, message, command=None, stdout=None, stderr=None):
        super().__init__(message)
        self.info = FailureInfo(category, message, command, stdout, stderr)


@dataclass
class RunResult:
    run_id: str
    directory: str
    status: str = 'RUNNING'
    schema_version: int = 2
    config: dict[str, Any] = field(default_factory=dict)
    cases: list[dict[str, Any]] = field(default_factory=list)
    runtime: float = 0.0
    failure: FailureInfo | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    artifacts: list[str] = field(default_factory=list)

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, value):
        value = dict(value)
        if value.get('failure'):
            value['failure'] = FailureInfo(**value['failure'])
        return cls(**value)
