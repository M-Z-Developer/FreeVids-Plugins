from pathlib import Path

p = Path('peertube/src/main/java/org/pipepipe/plugin/peertube/extractors/PeertubeStreamExtractor.java')
s = p.read_text(encoding='utf-8')

if 'isOnInstanceHost' in s:
    print('already patched')
    raise SystemExit(0)

a_old = '''                // Extract stream version of streams first: prefer the absolute fileUrl, then
                // fall back to the instance-relative fileDownloadUrl of older instances
                String url = stream.getString(FILE_URL);
                if (isNullOrEmpty(url)) {
                    url = stream.getString(FILE_DOWNLOAD_URL);
                }'''
a_new = '''                // Normally use fileUrl first. When the instance stores media on another host
                // (S3/MinIO object storage) that host may refuse unsigned requests, while the
                // instance-served fileDownloadUrl redirects to a signed URL. In that case only,
                // prefer the instance-served download URL.
                final String rawFile = stream.getString(FILE_URL);
                final String rawDl = stream.getString(FILE_DOWNLOAD_URL);
                final boolean preferDl = !isNullOrEmpty(rawDl) && !isNullOrEmpty(rawFile)
                        && !isOnInstanceHost(absoluteUrl(rawFile));
                String url = preferDl ? rawDl : rawFile;
                if (isNullOrEmpty(url)) {
                    url = preferDl ? rawFile : rawDl;
                }'''
assert a_old in s, 'A missing'
s = s.replace(a_old, a_new, 1)

guard_old = '''        // Then add HLS streams
        if (!isNullOrEmpty(playlistUrl)) {'''
guard_new = '''        // Then add HLS streams
        if (!isNullOrEmpty(playlistUrl) && isOnInstanceHost(playlistUrl)) {'''
assert s.count(guard_old) == 2, 'E count ' + str(s.count(guard_old))
s = s.replace(guard_old, guard_new)

helper_anchor = '''    private String absoluteUrl(@Nullable final String url) {'''
helper_new = '''    private boolean isOnInstanceHost(@Nonnull final String url) {
        try {
            final java.net.URI base = java.net.URI.create(baseUrl);
            final java.net.URI other = java.net.URI.create(url);
            final String bh = base.getHost();
            final String oh = other.getHost();
            if (bh == null || oh == null) {
                return false;
            }
            final String bl = bh.toLowerCase(Locale.ROOT);
            final String ol = oh.toLowerCase(Locale.ROOT);
            return ol.equals(bl) || ol.endsWith("." + bl);
        } catch (final Exception e) {
            return false;
        }
    }

    private String absoluteUrl(@Nullable final String url) {'''
if helper_anchor not in s:
    helper_anchor = '''    @Nonnull
    private String absoluteUrl(@Nullable final String url) {'''
    helper_new = '''    private boolean isOnInstanceHost(@Nonnull final String url) {
        try {
            final java.net.URI base = java.net.URI.create(baseUrl);
            final java.net.URI other = java.net.URI.create(url);
            final String bh = base.getHost();
            final String oh = other.getHost();
            if (bh == null || oh == null) {
                return false;
            }
            final String bl = bh.toLowerCase(Locale.ROOT);
            final String ol = oh.toLowerCase(Locale.ROOT);
            return ol.equals(bl) || ol.endsWith("." + bl);
        } catch (final Exception e) {
            return false;
        }
    }

    @Nonnull
    private String absoluteUrl(@Nullable final String url) {'''
assert helper_anchor in s, 'F missing'
s = s.replace(helper_anchor, helper_new, 1)

p.write_text(s, encoding='utf-8')
print('patch7 OK')
