class SheetaError(Exception):
    """sheeta_utils が送出する例外の基底クラス."""


class InvalidUrlError(SheetaError):
    """sheeta のページとして解釈できない URL."""


class ApiError(SheetaError):
    """API へのリクエストの失敗, または想定外の応答."""
