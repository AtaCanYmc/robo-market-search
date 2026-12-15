// Shared workflow logic; the caller provides a read-only GitHub API adapter.
export function isApplicationRelease(release) {
  return Boolean(release && !release.draft && release.published_at && /^v\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?$/.test(release.tag_name));
}

function validate(release) {
  if (!isApplicationRelease(release) || !Number.isSafeInteger(release.id) || release.id <= 0) throw new Error("Select an existing published application release (vX.Y.Z), not a draft or SDK release");
  return release;
}

export async function resolveDesktopRelease(api, { tag = "", eventTag = "" } = {}) {
  const requested = tag.trim();
  const explicit = requested && requested.toLowerCase() !== "latest" ? requested : eventTag;
  if (explicit) {
    if (!/^v\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?$/.test(explicit)) throw new Error("Desktop builds require an application release tag, for example v1.15.0");
    const release = validate(await api.byTag(explicit));
    if (release.tag_name !== explicit) throw new Error("GitHub returned a different release tag");
    return release;
  }
  let latest;
  try { latest = await api.latest(); } catch (error) { if (error.status !== 404) throw error; }
  if (isApplicationRelease(latest) && !latest.prerelease) return validate(latest);
  // SDK releases may be GitHub's global latest; choose the latest stable app.
  const releases = (await api.list()).filter(release => isApplicationRelease(release) && !release.prerelease);
  releases.sort((a, b) => b.published_at.localeCompare(a.published_at));
  if (!releases.length) throw new Error("No published stable application release exists; no release will be created");
  return validate(releases[0]);
}
