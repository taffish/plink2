FROM debian:12-slim@sha256:3783cc01769c7b2b1b83a5c5ad96c815348e28ed7da68e2e3687004faa906251 AS builder

ENV DEBIAN_FRONTEND=noninteractive
ARG PLINK2_VERSION=2.0.0-b.1.6
ARG PLINK2_COMMIT=23d5bc5dc3c1e8ebbe8fac8fabfe74010c240627
ARG PLINK2_TAG=v2.0.0-b.1.6
ARG PLINK2_SHA256=04e38fb1f0f8dbca7d69f828aad9dfcdd6dab5e4e2e675471744640ee9f10218

# The base digest does not freeze live APT repositories. Revisions may disappear.
# Diagnose transport/index/removal separately; new inputs require both native builds
# and offline smoke plus real-wrapper verification against official Debian sources.
RUN apt-get -o Acquire::Retries=4 update \
 && apt-get -o Acquire::Retries=4 install -y --no-install-recommends \
      ca-certificates \
      curl \
      build-essential \
      liblapack-dev \
      liblapacke-dev \
      libopenblas-dev \
      zlib1g-dev \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /tmp/plink2-build

# A fixed tag and SHA256 do not guarantee permanent availability. Classify transport,
# removal and corruption; accept old bytes only from a trusted matching copy. New
# source needs reviewed identity/licenses and full testing, never bypassed hashes.
RUN set -eux; \
    curl --retry 4 --retry-all-errors --connect-timeout 20 -fsSL "https://codeload.github.com/chrchang/plink-ng/tar.gz/refs/tags/${PLINK2_TAG}" -o plink2.tar.gz; \
    echo "${PLINK2_SHA256}  plink2.tar.gz" | sha256sum -c -; \
    tar -xzf plink2.tar.gz; \
    src="plink-ng-${PLINK2_VERSION}/2.0"; \
    make -C "$src/build_dynamic" -j"$(nproc | awk '{print ($1>4?4:$1)}')" SFX=; \
    make -C "$src/utils/vcf_subset" -j"$(nproc | awk '{print ($1>4?4:$1)}')" SFX=; \
    make -C "$src/utils/ldsc" -j"$(nproc | awk '{print ($1>4?4:$1)}')" SFX=; \
    make -C "$src/utils/mtag" -j"$(nproc | awk '{print ($1>4?4:$1)}')" SFX=; \
    mkdir -p /opt/plink2/bin /opt/plink2/share/doc/plink2 /opt/plink2/share/licenses/plink2; \
    cp "$src/build_dynamic/plink2" /opt/plink2/bin/plink2; \
    cp "$src/utils/vcf_subset/vcf_subset" /opt/plink2/bin/vcf_subset; \
    cp "$src/utils/ldsc/ldsc" /opt/plink2/bin/ldsc; \
    cp "$src/utils/mtag/mtag" /opt/plink2/bin/mtag; \
    cp "$src/README.md" /opt/plink2/share/doc/plink2/README.md; \
    cp "$src/COPYING" /opt/plink2/share/licenses/plink2/COPYING; \
    cp "$src/COPYING.LESSER" /opt/plink2/share/licenses/plink2/COPYING.LESSER; \
    cp "$src/simde/COPYING" /opt/plink2/share/licenses/plink2/simde-COPYING; \
    cp "$src/libdeflate/COPYING" /opt/plink2/share/licenses/plink2/libdeflate-COPYING; \
    cp "$src/zstd/COPYING" /opt/plink2/share/licenses/plink2/zstd-COPYING; \
    cp "$src/zstd/LICENSE" /opt/plink2/share/licenses/plink2/zstd-LICENSE; \
    cp "$src/include/LICENSE.QD" /opt/plink2/share/licenses/plink2/LICENSE.QD; \
    { \
      echo "PLINK 2.0 ${PLINK2_VERSION}"; \
      echo "Tag: ${PLINK2_TAG}"; echo "Commit: ${PLINK2_COMMIT}"; \
      echo "Source: https://github.com/chrchang/plink-ng/archive/refs/tags/${PLINK2_TAG}.tar.gz"; \
      echo "SHA256: ${PLINK2_SHA256}"; \
      echo "Build: 2.0/build_dynamic plink2 plus 2.0/utils/{vcf_subset,ldsc,mtag}"; \
      echo "BLAS/LAPACK: Debian OpenBLAS/LAPACK dynamic libraries"; \
      echo "CPU baseline: upstream build_dynamic defaults NO_AVX2=1 NO_SSE42=1"; \
    } > /opt/plink2/share/doc/plink2/source.txt; \
    chmod 0755 /opt/plink2/bin/plink2 /opt/plink2/bin/vcf_subset /opt/plink2/bin/ldsc /opt/plink2/bin/mtag; \
    strip /opt/plink2/bin/plink2 /opt/plink2/bin/vcf_subset /opt/plink2/bin/ldsc /opt/plink2/bin/mtag

# Keep the upstream pgenlib I/O utility built by build_dynamic as well.
RUN cp "/tmp/plink2-build/plink-ng-${PLINK2_VERSION}/2.0/build_dynamic/pgen_compress" /opt/plink2/bin/pgen_compress \
 && chmod 0755 /opt/plink2/bin/pgen_compress \
 && strip /opt/plink2/bin/pgen_compress \
 && printf '%s\n' 'Bundled I/O utility: 2.0/build_dynamic/pgen_compress (same source tag)' >> /opt/plink2/share/doc/plink2/source.txt

FROM debian:12-slim@sha256:3783cc01769c7b2b1b83a5c5ad96c815348e28ed7da68e2e3687004faa906251

ENV DEBIAN_FRONTEND=noninteractive

# Final-stage APT is also live, not a complete input lock; apply the same checks.
# Published identities stay immutable; repairs require a successor.
RUN apt-get -o Acquire::Retries=4 update \
 && apt-get -o Acquire::Retries=4 install -y --no-install-recommends \
      ca-certificates \
      bash \
      curl \
      python3 \
      gawk \
      gzip \
      grep \
      liblapack3 \
      liblapacke \
      libopenblas0-pthread \
      sed \
      zlib1g \
 && rm -rf /var/lib/apt/lists/*

COPY --from=builder /opt/plink2 /opt/plink2
# Resource URLs/sizes/hashes are pinned but may disappear; retain resource terms.
# Never refresh hashes on failure. Use trusted matching --source-dir bytes, or
# review a new catalog identity and repeat the complete resource tests.
COPY docker/plink2-resources /opt/plink2/bin/plink2-resources
COPY --chmod=0644 src/resource_validation.py /opt/plink2/bin/resource_validation.py
COPY --chmod=0644 src/resources.json /opt/plink2/share/resources.json
RUN ln -s ../share/resources.json /opt/plink2/bin/resources.json
COPY docker/plink2-smoke /opt/plink2/bin/plink2-smoke

RUN chmod 0755 /opt/plink2/bin/plink2-resources /opt/plink2/bin/plink2-smoke

# Only stable executable identity and a tiny PGEN belong in the image build.
# Keep exit status independent of output; full help, ABI and numerical checks
# run on each native candidate after the build, not in a QEMU pipeline.
RUN set -eu; \
    for cmd in plink2 vcf_subset ldsc mtag pgen_compress; do \
      test -x "/opt/plink2/bin/$cmd"; ln -s "/opt/plink2/bin/$cmd" "/usr/local/bin/$cmd"; \
    done; \
    tmp="$(mktemp -d)"; cd "$tmp"; \
    plink2 --version > version.txt; \
    grep -E '^PLINK v2[.]0[.]0-b[.]1[.]6( |$)' version.txt >/dev/null; \
    plink2 --dummy 8 12 --threads 1 --memory 640 --make-pgen --out tiny > build.log; \
    for f in tiny.pgen tiny.pvar tiny.psam; do test -s "$f"; done; \
    cd /; rm -rf -- "$tmp"

ENV TAFFISH_ENV=TAFFISH
ENV TAFFISH_NAME=plink2 TAFFISH_VERSION=2.0.0-b.1.6 TAFFISH_RELEASE=1
ENV PATH=/opt/plink2/bin:${PATH}

WORKDIR /work
