# Compose auth access review

This applies only to deployments using the separate Caddy `auth:8081` service,
not the Fly.io public web container. No schema migration is required.

## Before rollout

1. Back up the auth database privately, retaining file permissions. Preserve
   `SECRET_KEY` for the initial upgrade unless the incident review calls for
   invalidating sessions.
2. Set `SITE_URL` to the public **HTTPS origin**, without a path. Add
   `AUTH_REVIEW_KEY` to the auth service's Compose environment from a protected
   file or secret manager. Generate an independent, random value of at least
   32 characters (for example, with `openssl rand -hex 32`). Do not commit it, put
   it in any application URL, reuse the session key, or send it over chat.
3. Keep the auth port off the host's public port mappings. Access the review
   queue only through the configured HTTPS origin. Never use HTTP for its
   credentials. Keep Authorization headers and request bodies out of logs.
4. Configure the reviewer to visit `/auth/review` and sign in as `reviewer` with
   the new key. Exercise one synthetic request before reopening access.
   If the key/origin is not configured, new access requests and the review
   queue return 503; existing logins are not intentionally disabled.

## Approving requests

- Whitelist entries no longer create accounts, and old automatic-signup forms
  route to manual review. Existing approved accounts are unchanged by this
  deployment. SQLite pending rows are retained.
- Previously sent approve/reject URLs no longer perform any action. The local
  reviewer queue is their replacement. GET only displays pending requests;
  approval and rejection require an authenticated explicit POST from the
  configured site. The display is limited to the first 100 requests.
- Independently verify the identity and control of the login email, using a
  known official contact as a cross-check and a direct reply from the applicant
  at the requested address. Do not trust the two addresses supplied on a form
  solely because they match. Then check the confirmation box and approve.
  If the old notification exposed details or there is doubt about the origin
  of a pending request, reject it and ask the verified person to file again.
- Browser polls/preview systems cannot approve by opening a link. Refresh the
  queue if you revisit it in an open tab.
- `NTFY_TOPIC`, if set, now receives only generic activity notices. No applicant
  fields, decision link, or token is sent. If delivery fails or is unavailable,
  check the review queue directly. Third-party notification history from the
  old implementation is not removed by this update; review that retention
  separately and rotate the topic if it was shared more widely than intended.

## Earlier account activity

Separately review accounts created through the former automatic signup flow.
Confirm or revoke unverified accounts and rotate the JWT signing key if suspect
sessions must be invalidated. Removing an account alone on the old deployment
does not revoke an already issued token. A signing-key rotation logs out all
users; sequence it with the operator. Do not publish applicant or account data.

## Offline tests

```sh
python -m pip install -r auth/requirements-test.txt
python -m unittest discover -s auth/tests -v
```

Use a fresh test database. Tests do not contact ntfy, SMTP or a live site.
