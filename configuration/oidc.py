# Single sign-on with Authentik over OpenID Connect (client "netbox", see the showroom-identity repository:
# authentik/blueprints/netbox-sso.yaml and README). The endpoint, client id and secret come from the environment
# (docker-compose.override.yml, secret in the git-ignored .env); this file holds what environment variables cannot
# express: the pipeline and the group names, which contain spaces ("authentik Admins").
#
# Off when SOCIAL_AUTH_OIDC_KEY is not set (stock stack, netbox-worker). Local accounts (break-glass admin) still sign in
# with the login form, and API tokens are unchanged.
from os import environ

if environ.get('SOCIAL_AUTH_OIDC_KEY'):
    # Login button "Authentik" on /login/; the user is created at the first login
    REMOTE_AUTH_ENABLED = True
    REMOTE_AUTH_BACKEND = ['social_core.backends.open_id_connect.OpenIdConnectAuth']
    REMOTE_AUTH_AUTO_CREATE_USER = True
    SOCIAL_AUTH_BACKEND_ATTRS = {'oidc': ('Authentik', None)}

    # The profile scope carries the `groups` claim
    SOCIAL_AUTH_OIDC_SCOPE = ['openid', 'profile', 'email']
    # Authentik's certificate comes from the lab Vault PKI: trust its root CA for the OIDC calls only (a global
    # REQUESTS_CA_BUNDLE would break the calls to public sites, such as the release check)
    SOCIAL_AUTH_OIDC_VERIFY_SSL = environ.get('SOCIAL_AUTH_OIDC_CA_BUNDLE', True)

    # Administrators: superuser, like the same groups in LibreNMS and Semaphore. netops and netreadonly get read-only
    # rights from the NetBox permission "sso-read-only" (showroom-identity, scripts/netbox-sso-permissions.sh).
    SOCIAL_AUTH_OIDC_SUPERUSER_GROUPS = ['authentik Admins', 'netadmin']

    # NetBox default pipeline plus the showroom steps (sso/pipeline.py, copied into the image as netbox.showroom_sso)
    SOCIAL_AUTH_PIPELINE = (
        'social_core.pipeline.social_auth.social_details',
        'social_core.pipeline.social_auth.social_uid',
        'social_core.pipeline.social_auth.social_user',
        'social_core.pipeline.user.get_username',
        'netbox.showroom_sso.associate_by_username',
        'social_core.pipeline.user.create_user',
        'social_core.pipeline.social_auth.associate_user',
        'netbox.authentication.user_default_groups_handler',
        'netbox.showroom_sso.sync_groups',
        'social_core.pipeline.social_auth.load_extra_data',
        'social_core.pipeline.user.user_details',
    )
