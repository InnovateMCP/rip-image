"""Typed errors with stable CLI exit codes."""

from __future__ import annotations

from typing import Any


class ReaImageError(Exception):
    """Base class for expected REA Image failures."""

    code = "rea_image_error"
    exit_code = 1

    def __init__(self, message: str, *, detail: Any | None = None):
        super().__init__(message)
        self.message = message
        self.detail = detail

    def as_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"ok": False, "code": self.code, "error": self.message}
        if self.detail is not None:
            out["detail"] = self.detail
        return out


class InputError(ReaImageError):
    code = "input_error"
    exit_code = 2


class UnsupportedFormatError(InputError):
    code = "unsupported_format"


class CorruptImageError(InputError):
    code = "corrupt_image"


class ImageTooLargeError(InputError):
    code = "image_too_large"


class ConfigError(ReaImageError):
    code = "config_error"
    exit_code = 3


class ProviderError(ReaImageError):
    code = "provider_error"
    exit_code = 4


class OutputError(ReaImageError):
    code = "output_error"
    exit_code = 5


class OutputExistsError(OutputError):
    code = "output_exists"


class AnalysisError(ReaImageError):
    code = "analysis_error"
    exit_code = 6
