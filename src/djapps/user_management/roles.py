from django.contrib.auth.models import Group, Permission

ROLE_GUEST = "guest"
ROLE_USER = "user"
ROLE_DEVELOPER = "developer"
ROLE_RESEARCHER = "researcher"
ROLE_EDITOR = "editor"
ROLE_ADMIN = "admin"
ROLE_SUPER_ADMIN = "super_admin"

ACCOUNT_ORIGIN_STAFF = "staff"
ACCOUNT_ORIGIN_PUBLIC = "public"
ACCOUNT_ORIGIN_SOCIAL = "social"

# Publishing, review, and API-key roles. Public registration and OAuth stay on ROLE_USER.
PRIVILEGED_GROUPS = frozenset(
    {
        ROLE_DEVELOPER,
        ROLE_RESEARCHER,
        ROLE_EDITOR,
        ROLE_ADMIN,
        ROLE_SUPER_ADMIN,
    }
)

ADMIN_GROUPS = (ROLE_ADMIN, ROLE_SUPER_ADMIN)
DEFAULT_GROUPS = [
    ROLE_GUEST,
    ROLE_USER,
    ROLE_DEVELOPER,
    ROLE_RESEARCHER,
    ROLE_EDITOR,
    ROLE_ADMIN,
    ROLE_SUPER_ADMIN,
]

DATASET_READ_PERMISSIONS = ("datasets.view_dataset",)

DATASET_EDITOR_PERMISSIONS = (
    "datasets.view_dataset",
    "datasets.add_dataset",
    "datasets.change_dataset",
    "datasets.delete_dataset",
)

DATASET_EDITOR_REQUIRED_PERMISSIONS = tuple(
    permission
    for permission in DATASET_EDITOR_PERMISSIONS
    if permission != "datasets.view_dataset"
)

DATASET_ADMIN_PERMISSIONS = (
    "datasets.view_dataset",
    "datasets.view_all_dataset",
    "datasets.add_dataset",
    "datasets.change_dataset",
    "datasets.delete_dataset",
    "datasets.review_dataset",
    "datasets.publish_dataset",
)

DATASET_ADMIN_REQUIRED_PERMISSIONS = tuple(
    permission
    for permission in DATASET_ADMIN_PERMISSIONS
    if permission != "datasets.view_dataset"
)

DATASET_TAXONOMY_ADMIN_PERMISSIONS = (
    "datasets.add_category",
    "datasets.change_category",
    "datasets.delete_category",
    "datasets.add_tag",
    "datasets.change_tag",
    "datasets.delete_tag",
)

USER_ADMIN_PERMISSIONS = (
    "user_management.view_user",
    "user_management.add_user",
    "user_management.change_user",
)

SUPER_ADMIN_EXTRA_PERMISSIONS = ("user_management.delete_user",)

DEVELOPER_API_PERMISSIONS = (
    "gateway.add_apiconsumer",
    "gateway.view_apiconsumer",
    "gateway.change_apiconsumer",
    "gateway.add_apikey",
    "gateway.view_apikey",
    "gateway.change_apikey",
    "gateway.view_apiusagelog",
)

GROUP_PERMISSION_MAP = {
    ROLE_GUEST: (),
    ROLE_USER: DATASET_READ_PERMISSIONS,
    ROLE_DEVELOPER: DATASET_READ_PERMISSIONS + DEVELOPER_API_PERMISSIONS,
    ROLE_RESEARCHER: DATASET_READ_PERMISSIONS,
    ROLE_EDITOR: DATASET_EDITOR_PERMISSIONS,
    ROLE_ADMIN: (
        DATASET_ADMIN_PERMISSIONS
        + DATASET_TAXONOMY_ADMIN_PERMISSIONS
        + USER_ADMIN_PERMISSIONS
        + DEVELOPER_API_PERMISSIONS
    ),
    ROLE_SUPER_ADMIN: (
        DATASET_ADMIN_PERMISSIONS
        + DATASET_TAXONOMY_ADMIN_PERMISSIONS
        + USER_ADMIN_PERMISSIONS
        + SUPER_ADMIN_EXTRA_PERMISSIONS
        + DEVELOPER_API_PERMISSIONS
    ),
}


def resolve_permissions(permission_labels):
    permissions = []
    missing = []

    for label in permission_labels:
        app_label, codename = label.split(".", 1)
        permission = Permission.objects.filter(
            content_type__app_label=app_label,
            codename=codename,
        ).first()
        if permission is None:
            missing.append(label)
            continue
        permissions.append(permission)

    return permissions, missing


def ensure_group_permissions(group_name):
    if group_name not in GROUP_PERMISSION_MAP:
        raise ValueError(f"Unknown group name: {group_name}")

    group, _ = Group.objects.get_or_create(name=group_name)
    permissions, missing = resolve_permissions(GROUP_PERMISSION_MAP[group_name])
    group.permissions.set(permissions)
    return group, missing


def privileged_group_names(names):
    return sorted(set(names) & PRIVILEGED_GROUPS)


def public_account_cannot_hold(origin, names):
    """Member accounts from public registration or OAuth cannot publish."""
    if origin == ACCOUNT_ORIGIN_STAFF:
        return []
    return privileged_group_names(names)


def ensure_default_user_group(user):
    if getattr(user, "is_superuser", False):
        return None

    group, _ = ensure_group_permissions(ROLE_USER)
    user.groups.add(group)
    return group


def sync_user_groups(user, groups):
    desired_names = {group.name for group in groups}
    if not getattr(user, "is_superuser", False):
        desired_names.add(ROLE_USER)

    group_by_name = {group.name: group for group in groups}
    resolved_groups = []
    for name in sorted(desired_names):
        if name in GROUP_PERMISSION_MAP:
            resolved_groups.append(ensure_group_permissions(name)[0])
        else:
            resolved_groups.append(group_by_name[name])

    user.groups.set(resolved_groups)
    return resolved_groups
