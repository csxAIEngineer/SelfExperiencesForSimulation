"""Contract and protocol-gap errors. Gaps must stop a layer, not invent a rule."""

from __future__ import annotations


class ContractError(Exception):
    def __init__(self, missing: list[str]):
        self.missing = list(missing)
        msg = "输入契约未满足，拒绝执行。缺项：" + "；".join(self.missing)
        super().__init__(msg)


class ProtocolGap(Exception):
    def __init__(self, gaps: list[str]):
        self.gaps = list(gaps)
        msg = "协议未覆盖，已停止，未发明判据：" + "；".join(self.gaps)
        super().__init__(msg)
