import copy
from dataclasses import replace
from typing import TypeVar


T = TypeVar("T", bound="DerivableDataclass")


class DerivableDataclass:
    def derive(self: T, **changes) -> T:
        """基于当前对象派生新对象（浅拷贝 + 修改字段）"""
        base = copy.copy(self)  # 浅拷贝，保证不是同一个实例
        return replace(base, **changes)

    def deep_derive(self: T, **changes) -> T:
        """基于当前对象派生新对象（浅拷贝 + 修改字段）"""
        base = copy.deepcopy(self)  # 浅拷贝，保证不是同一个实例
        return replace(base, **changes)
