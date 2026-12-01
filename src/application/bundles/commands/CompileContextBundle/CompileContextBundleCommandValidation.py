from __future__ import annotations
from application.bundles.commands.CompileContextBundle.CompileContextBundleCommand import CompileContextBundleCommand
from domain.bundles import SUPPORTED_EXPORT_FORMATS
from domain.common import DomainError

class CompileContextBundleCommandValidation:
    def validate(self, request: CompileContextBundleCommand) -> list[DomainError]:
        errs: list[DomainError] = []
        if not request.name.strip():
            errs.append(DomainError.validation("empty_bundle_name", "El nombre del bundle es obligatorio."))
        if request.max_tokens < 1:
            errs.append(DomainError.validation("invalid_max_tokens", "max_tokens debe ser mayor que cero."))
        if request.export_format.strip().lower() not in SUPPORTED_EXPORT_FORMATS:
            errs.append(DomainError.validation("unknown_export_format", f"Formato no soportado: '{request.export_format}'."))
        return errs
