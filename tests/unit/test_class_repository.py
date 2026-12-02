from models.class_model import FitnessClass
from models.enums import UserRole


def test_to_save_and_find_class(class_repository):
    saved = class_repository.save(
        FitnessClass(title="Yoga", capacity=30)
    )

    found = class_repository.find_by_id(saved.id)

    assert found.title == "Yoga"
    assert found.instructor_id is None


def test_to_find_all_classes(class_repository, make_class):
    make_class("Yoga")
    make_class("Pilates")

    titles = [c.title for c in class_repository.find_all()]

    assert titles == ["Yoga", "Pilates"]


def test_find_class_by_instructor(class_repository, make_user, make_class):
    first = make_user(UserRole.INSTRUCTOR)
    second = make_user(UserRole.INSTRUCTOR)

    make_class("Yoga", instructor=first)
    make_class("Pilates", instructor=first)
    make_class("Spin", instructor=second)

    classes = class_repository.find_class_by_instructor(first.id)

    assert [c.title for c in classes] == ["Yoga", "Pilates"]


def test_unassign_instructor(class_repository, make_user, make_class):
    instructor = make_user(UserRole.INSTRUCTOR)
    fitness_class = make_class(instructor=instructor)

    class_repository.unassign_instructor(instructor.id)

    assert class_repository.find_by_id(fitness_class.id).instructor_id is None


def test_delete_class(class_repository, make_class):
    fitness_class = make_class()

    assert class_repository.delete(fitness_class.id) is True
    assert class_repository.find_by_id(fitness_class.id) is None
    assert class_repository.delete(fitness_class.id) is False
