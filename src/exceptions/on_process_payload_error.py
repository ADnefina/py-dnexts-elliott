from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from models.job_payload import JobPayload


class OnProcessPayloadError(Exception):
    """
    在 OnProcessPayloadError 回调中出现错误时抛出。
    """

    def __init__(self, job_id: int, payload: "JobPayload", message: str):
        self.job_id = job_id
        self.payload = payload
        self.message = message
        super().__init__(message)

    def __str__(self) -> str:
        cls_name = self.__class__.__name__
        return f"{cls_name}: job_id={self.job_id}, message={self.message}, payload={repr(self.payload)}"


if __name__ == "__main__":
    try:
        raise OnProcessPayloadError(42, JobPayload(data="xxx"), "无效的 payload")
    except Exception as e:
        print(str(e))
