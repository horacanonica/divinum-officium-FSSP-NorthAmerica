# --- STAGE 1: Build Info ---
FROM public.ecr.aws/docker/library/alpine:latest AS gitinfo
RUN apk add git
COPY .git /build/
WORKDIR /build

RUN echo "{" > /build/buildinfo && \
    echo "  \"build-date\": \"$(date +%s)\", " >> /build/buildinfo && \
    echo "  \"build-date-human\": \"$(date)\", " >> /build/buildinfo && \
    echo "  \"commit\": \"$(git rev-parse HEAD)\", " >> /build/buildinfo && \
    echo "  \"branch\": \"$(git rev-parse --abbrev-ref HEAD)\"" >> /build/buildinfo && \
    echo "}" >> /build/buildinfo

# --- STAGE 2: Final Container ---
FROM perl:5.40-slim AS final
LABEL maintainer="Thomas Randall <thomas.james.randall@gmail.com>"

# 1. System dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libperl-dev \
    libssl-dev \
    zlib1g-dev \
    libcgi-pm-perl \
    libcgi-session-perl \
    libhttp-message-perl \
    liburi-perl \
    libwww-perl \
    libplack-perl \
    perl-modules \
    wget \
    cron \
    python3 \
    && rm -rf /var/lib/apt/lists/*

# 2. Plack Stack — pin Plack to 1.0050 which reverts the breaking return_405 change
RUN cpanm --notest \
    MIYAGAWA/Plack-1.0050.tar.gz \
    Starman \
    Plack::App::CGIBin \
    CGI::Compile \
    CGI::Emulate::PSGI \
    CGI::Session

# 3. Process management — detect arch so this works on both x86_64 and ARM
RUN ARCH=$(uname -m) && \
    if [ "$ARCH" = "x86_64" ]; then \
        DUMB_INIT_ARCH="x86_64"; \
    elif [ "$ARCH" = "aarch64" ]; then \
        DUMB_INIT_ARCH="aarch64"; \
    else \
        echo "Unsupported architecture: $ARCH" && exit 1; \
    fi && \
    wget -O /usr/local/bin/dumb-init \
        "https://github.com/Yelp/dumb-init/releases/download/v1.2.5/dumb-init_1.2.5_${DUMB_INIT_ARCH}" && \
    chmod +x /usr/local/bin/dumb-init

WORKDIR /var/www

# 4. Copy code and set permissions
COPY web /var/www/web
COPY lexicon-tools /var/www/lexicon-tools
COPY app.psgi /var/www/app.psgi
COPY docker/PublicWebPolicy.pm /var/www/PublicWebPolicy.pm

# Administrative batch tools and the offline Mass generator are not public entry points.
RUN rm -rf /var/www/web/cgi-bin/admin && rm -f /var/www/web/cgi-bin/missa/Emissa.pl

COPY warm-ordo-cache.sh /usr/local/bin/warm-ordo-cache.sh
COPY docker/warm-ordo-cache.py /usr/local/bin/warm-ordo-cache.py
COPY docker/web-supervisor.py /usr/local/bin/web-supervisor.py
COPY --from=gitinfo /build/buildinfo /var/www/web/buildinfo

RUN perl /var/www/lexicon-tools/build_lexicon_storable.pl

RUN find /var/www/web -type d -exec chmod 755 {} + && \
    find /var/www/web -type f -exec chmod 644 {} + && \
    find /var/www/web/cgi-bin -type f -name "*.pl" -exec chmod +x {} + && \
    chmod +x /usr/local/bin/warm-ordo-cache.sh && \
    mkdir -p /var/www/web/ordo-cache /var/www/run && \
    chown www-data:www-data /var/www/run

# 5. Internalize URLs
RUN grep -rl 'divinumofficium.com' /var/www/web | xargs sed -i 's|https\?://divinumofficium\.com/|/|g'

# 6. Set up nightly cron job to warm the ordo cache at 2:00 AM UTC
# Runs as root so the mounted cache and log remain writable.
RUN echo "0 2 * * * root /usr/local/bin/warm-ordo-cache.sh >> /var/log/ordo-cache-warm.log 2>&1" \
    > /etc/cron.d/ordo-cache && \
    chmod 644 /etc/cron.d/ordo-cache

# 7. Clear any debug environment that might have leaked in
ENV PERL5OPT=""
ENV PERL5DB=""
ENV PERLDB_OPTS=""

USER root

ENTRYPOINT ["/usr/local/bin/dumb-init", "--"]

# Supervise Starman; exit on sustained HTTP failure so the platform can recover.
CMD ["python3", "/usr/local/bin/web-supervisor.py"]
