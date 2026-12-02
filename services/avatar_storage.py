import uuid
from pathlib import Path

from config import MAX_AVATAR_BYTES
from exceptions import BadRequestError

URL_PREFIX = "/media/avatars/"


class AvatarStorage:
    """Saves profile pictures on disk and hands back their public URL path."""

    def __init__(self, media_dir: Path, max_bytes: int = MAX_AVATAR_BYTES):
        self.directory = Path(media_dir) / "avatars"
        self.max_bytes = max_bytes

    def save(self, user_id: int, content: bytes) -> str:
        if not content:
            raise BadRequestError("The file is empty")

        if len(content) > self.max_bytes:
            megabytes = self.max_bytes // (1024 * 1024)
            raise BadRequestError(f"The image must be {megabytes} MB or smaller")

        extension = self._detect_extension(content)

        self.directory.mkdir(parents=True, exist_ok=True)

        filename = f"{user_id}-{uuid.uuid4().hex[:12]}.{extension}"
        (self.directory / filename).write_bytes(content)

        return f"{URL_PREFIX}{filename}"

    def delete(self, url: str | None) -> None:
        """Remove a stored picture. External URLs are left alone."""

        if not url or not url.startswith(URL_PREFIX):
            return

        # .name drops any folder part, so a stored value can never point
        # outside the avatars folder.
        (self.directory / Path(url).name).unlink(missing_ok=True)

    @staticmethod
    def _detect_extension(content: bytes) -> str:
        # Decided from the file's own first bytes, never from its name or the
        # browser's claim, so only real images are accepted.
        if content.startswith(b"\xff\xd8\xff"):
            return "jpg"

        if content.startswith(b"\x89PNG\r\n\x1a\n"):
            return "png"

        if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
            return "webp"

        raise BadRequestError("Use a JPEG, PNG or WebP image")
