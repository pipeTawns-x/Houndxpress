#!/bin/sh
# Starts the production image: database, readers and web server.
set -eu

# Render tells each service its own address; any other host sets these variables itself.
if [ -n "${RENDER_EXTERNAL_HOSTNAME:-}" ]; then
    export DJANGO_ALLOWED_HOSTS="${DJANGO_ALLOWED_HOSTS:-$RENDER_EXTERNAL_HOSTNAME}"
    export DJANGO_CSRF_TRUSTED_ORIGINS="${DJANGO_CSRF_TRUSTED_ORIGINS:-https://$RENDER_EXTERNAL_HOSTNAME}"
    export HOUND_TRACKING_ORIGIN="${HOUND_TRACKING_ORIGIN:-https://$RENDER_EXTERNAL_HOSTNAME}"
fi

python manage.py migrate --noinput

# Simulated shipments and the two demo accounts. It does nothing unless HOUND_DEMO_SITE is true.
python manage.py prepare_demo_site

# The free plan has no scheduled jobs, so the readers may run here. Unset: they do not run.
if [ -n "${HOUND_READERS_EVERY_MINUTES:-}" ]; then
    (
        sleep 60 # the status pages are read from this same site, which has to be up
        while true; do
            python manage.py read_package_status || true
            python manage.py read_border_waits || true
            sleep $((HOUND_READERS_EVERY_MINUTES * 60))
        done
    ) &
fi

exec gunicorn config.wsgi
