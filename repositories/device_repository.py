from sqlmodel import Session, col, select

from models.device_model import Device
from repositories.base_repository import BaseRepository


class DeviceRepository(BaseRepository):

    def __init__(self, session: Session):
        super().__init__(session)

    def save(self, device: Device, commit: bool = True) -> Device:
        self.session.add(device)
        return self._persist(device, commit)

    def find_by_id(self, device_id: int) -> Device | None:
        return self.session.get(Device, device_id)

    def find_by_token_hash(self, token_hash: str) -> Device | None:
        statement = select(Device).where(Device.token_hash == token_hash)

        return self.session.exec(statement).first()

    def find_by_user(self, user_id: int) -> list[Device]:
        statement = (
            select(Device)
            .where(Device.user_id == user_id)
            .order_by(col(Device.id))
        )

        return list(self.session.exec(statement).all())

    def delete(self, device_id: int, commit: bool = True) -> bool:
        device = self.session.get(Device, device_id)

        if device is None:
            return False

        self.session.delete(device)
        self._persist(None, commit)

        return True
