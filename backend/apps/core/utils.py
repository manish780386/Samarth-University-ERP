from django.core.exceptions import ObjectDoesNotExist


def student_of(user):
    try:
        return user.student_profile
    except (ObjectDoesNotExist, AttributeError):
        return None


def faculty_of(user):
    try:
        return user.faculty_profile
    except (ObjectDoesNotExist, AttributeError):
        return None
