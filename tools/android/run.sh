#!/usr/bin/env bash
set -euo pipefail
[[ ${GITHUB_EVENT_NAME-} == workflow_dispatch && ${GITHUB_REF-} == refs/heads/main &&
   ${GITHUB_REPOSITORY-} == dpolyakov/ugoos-am3 && ${GITHUB_ACTOR-} == dpolyakov &&
   ${GITHUB_TRIGGERING_ACTOR-} == dpolyakov && ${GITHUB_RUN_ATTEMPT-} == 1 &&
   ${AM3_CONFIRM-} == true && ${GITHUB_SHA-} =~ ^[0-9a-f]{40}$ &&
   ${AM3_APPROVED_SHA-} == "$GITHUB_SHA" && ${RUNNER_ENVIRONMENT-} == self-hosted &&
   ${RUNNER_OS-} == Linux && ${RUNNER_ARCH-} == X64 ]] || exit 77

umask 077
export GIT_CONFIG_NOSYSTEM=1 GIT_TERMINAL_PROMPT=0 LANG=C.UTF-8
[[ $EUID != 0 && $(uname -sm) == 'Linux x86_64' && $(git rev-parse HEAD) == "$GITHUB_SHA" ]]
mountpoint -q /mnt/am3
python3 tools/android/verify.py capacity /mnt/am3
job=/mnt/am3/job
ANDROID_ROOT=$job/android
export HOME=$job/home
mkdir "$job" "$HOME" "$ANDROID_ROOT"
exec >"$job/private.log" 2>&1 </dev/null
bwrap --unshare-all --die-with-parent --ro-bind /usr /usr --symlink usr/lib /lib \
    --symlink usr/lib64 /lib64 /usr/bin/true
[[ $(git hash-object "$(command -v repo)") == 2526ab03fdc8eb364e9fa2e50441c49690a721d5 ]]
python3 scripts/preflight.py
export AM3_LAB=/mnt/am3/lab.tar.gz
python3 scripts/stage_kernel.py --verify
git lfs install --skip-repo
git config --global user.name 'AM3 Builder'
git config --global user.email 'builder@am3.invalid'
diff -u <(printf '%s\n' manifests/{am3.xml,aosp-tags.xml,base.rev,lineage-branches.xml}) \
        <(awk '{print $2}' manifests/SHA256SUMS | LC_ALL=C sort)
sha256sum -c --strict manifests/SHA256SUMS
base=$(<manifests/base.rev)
[[ $base =~ ^[0-9a-f]{40}$ ]]
tool=97dc5c1bd9527c2abe2183b16a4b7ef037dc34a7
project=$PWD
(
    cd "$ANDROID_ROOT"
    repo init -u https://github.com/LineageOS/android.git -b "$base" \
        --repo-url=https://gerrit.googlesource.com/git-repo --repo-rev="$tool" \
        --groups=all --platform=none --depth=1 --git-lfs --no-clone-bundle
    [[ $(git -C .repo/repo rev-parse HEAD) == "$tool" ]]
    [[ $(git -C .repo/manifests rev-parse HEAD) == "$base" ]]
    mkdir .repo/local_manifests
    cp "$project"/manifests/{am3,aosp-tags,lineage-branches}.xml .repo/local_manifests/
    (cd "$project" && python3 scripts/preflight.py --base "$ANDROID_ROOT/.repo/manifests")
    repo manifest -o "$job/plan.xml"
    python3 "$project/tools/android/verify.py" manifest "$job/plan.xml"
    repo sync --no-manifest-update --no-clone-bundle --fail-fast -c -j4
    [[ $(git -C .repo/repo rev-parse HEAD) == "$tool" ]]
    [[ $(git -C .repo/manifests rev-parse HEAD) == "$base" ]]
    repo manifest -r -o "$job/resolved.xml"
)
python3 tools/android/verify.py manifest "$job/resolved.xml"
python3 tools/android/verify.py inputs "$ANDROID_ROOT"
bash scripts/stage-am3.sh "$ANDROID_ROOT"

# Lineage lunch calls roomservice even when check_product succeeds. Mask it
# and give the build neither a network nor runner files/command channels.
bwrap --unshare-all --die-with-parent --new-session --clearenv \
    --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
    --ro-bind /etc/passwd /etc/passwd --ro-bind /etc/group /etc/group --ro-bind /etc/os-release /etc/os-release \
    --dev /dev --proc /proc --tmpfs /tmp --dir /home/builder \
    --bind "$ANDROID_ROOT" /src --chdir /src \
    --ro-bind /usr/bin/true /src/vendor/lineage/build/tools/roomservice.py \
    --setenv SHELL /bin/bash --setenv HOME /home/builder --setenv USER builder --setenv LANG C.UTF-8 \
    --setenv PATH /usr/bin:/bin --setenv BUILD_USERNAME builder --setenv BUILD_HOSTNAME am3 \
    /bin/bash --noprofile --norc -c '
        source build/envsetup.sh || exit 1
        lunch lineage_am3-userdebug || exit 1
        [[ $TARGET_PRODUCT == lineage_am3 && $TARGET_BUILD_VARIANT == userdebug ]] || exit 1
        m -j4 nothing || exit 1
        m -j4 systemimage vendorimage || exit 1
    '

# Only fixed names and hex digests reach the public job summary.
python3 tools/android/verify.py outputs "$ANDROID_ROOT/out/target/product/am3"
cd "$ANDROID_ROOT/out/target/product/am3"
[[ $PWD == "$(pwd -P)" ]]
for image in system.img vendor.img; do
    [[ -f $image && -s $image && ! -L $image ]]
done
sha256sum system.img vendor.img > "$job/SHA256SUMS"
(cd "$job" && sha256sum resolved.xml >> SHA256SUMS)
{
    printf '```\n%s  project\n%s  manifest-base\n%s  git-repo\n' "$GITHUB_SHA" "$base" "$tool"
    cat "$job/SHA256SUMS"
    printf '```\n'
} >> "$GITHUB_STEP_SUMMARY"