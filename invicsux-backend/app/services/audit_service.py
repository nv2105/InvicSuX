from __future__ import annotations

from uuid import UUID

from app.repositories.auth_repository import AuthRepository


class AuditService:
    def __init__(self, repository: AuthRepository) -> None:
        self.repository = repository

    async def log_event(
        self,
        *,
        user_id: UUID | None,
        action_type: str,
        module: str,
        description: str,
        ip_address: str | None,
    ) -> None:
        await self.repository.add_audit_log(
            user_id=user_id,
            action_type=action_type,
            module=module,
            description=description,
            ip_address=ip_address,
        )
