"""Social-auth pipeline steps for the Authentik OIDC login of the showroom.

Copied into the image as ``netbox.showroom_sso`` (Dockerfile-Plugins) and listed in ``SOCIAL_AUTH_PIPELINE``
(configuration/oidc.py). The groups come from the ``groups`` claim Authentik puts in the ``profile`` scope.
"""

import logging

logger = logging.getLogger('netbox.auth.showroom_sso')


def _claim_groups(response):
    """Return the group names of the ``groups`` claim, without empty or non-string values."""
    groups = response.get('groups') or []
    if isinstance(groups, str):
        groups = [groups]
    return [name for name in groups if isinstance(name, str) and name]


def associate_by_username(backend, details, response, user=None, *args, **kwargs):
    """Link a first OIDC login to the NetBox user that the former forward-auth SSO created with the same name.

    The link is made only when that user already belongs to one of the groups of the claim: the former SSO
    synchronised the Authentik groups, while local accounts (break-glass ``admin``, API service accounts) have
    none, so an Authentik user can never take over a local account that shares its name.
    """
    if user is not None:
        return None
    username = details.get('username')
    if not username:
        return None

    from users.models import User

    existing = User.objects.filter(username=username).first()
    if existing is None or existing.social_auth.exists():
        return None
    if not existing.groups.filter(name__in=_claim_groups(response)).exists():
        logger.warning(f"OIDC user {username}: a local NetBox user has this name but none of its groups, not linked")
        return None
    logger.info(f"OIDC user {username}: linked to the existing NetBox user")
    return {'user': existing, 'is_new': False}


def sync_groups(backend, user, response, *args, **kwargs):
    """Make the NetBox groups of the user equal to the ``groups`` claim, and grant superuser from SUPERUSER_GROUPS.

    Missing NetBox groups are created (without any permission: see showroom-identity, netbox-sso-permissions.sh).
    ``SOCIAL_AUTH_OIDC_SUPERUSER_GROUPS`` lists the groups whose members are NetBox superusers; anyone else loses it.
    """
    if user is None:
        return None

    from users.models import Group

    names = _claim_groups(response)
    groups = [Group.objects.get_or_create(name=name)[0] for name in names]
    user.groups.set(groups)

    superuser = bool(set(names) & set(backend.setting('SUPERUSER_GROUPS', [])))
    if user.is_superuser != superuser:
        user.is_superuser = superuser
        user.save(update_fields=['is_superuser'])
    logger.info(f"OIDC user {user.username}: groups {sorted(names)}, superuser {superuser}")
    return None
