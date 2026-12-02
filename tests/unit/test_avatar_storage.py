import pytest

from exceptions import BadRequestError
from services.avatar_storage import AvatarStorage

JPEG = b"\xff\xd8\xff\xe0" + b"0" * 50
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 50
WEBP = b"RIFF\x00\x00\x00\x00WEBP" + b"0" * 50


@pytest.mark.parametrize("content,extension", [(JPEG, "jpg"), (PNG, "png"), (WEBP, "webp")])
def test_real_images_are_accepted(avatar_storage, content, extension):
    url = avatar_storage.save(7, content)

    assert url.startswith("/media/avatars/7-")
    assert url.endswith(f".{extension}")


def test_non_images_are_rejected(avatar_storage):
    with pytest.raises(BadRequestError):
        avatar_storage.save(7, b"<svg><script>alert(1)</script></svg>")

    with pytest.raises(BadRequestError):
        avatar_storage.save(7, b"")


def test_oversized_images_are_rejected(tmp_path):
    storage = AvatarStorage(tmp_path, max_bytes=100)

    with pytest.raises(BadRequestError):
        storage.save(7, JPEG + b"0" * 200)


def test_delete_only_touches_local_files(avatar_storage, tmp_path):
    outside = tmp_path / "keep.txt"
    outside.write_text("keep")

    avatar_storage.delete("https://example.com/photo.jpg")
    avatar_storage.delete("/media/avatars/../../keep.txt")
    avatar_storage.delete(None)

    assert outside.exists()
