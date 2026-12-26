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
a_new = '''                // Prefer the instance-served download URL: instances with private object
                // storage (S3/MinIO) answer fileUrl with 403, while /download redirects to a
                // short-lived signed URL that the player can stream. Fall back to fileUrl.
                String url = stream.getString(FILE_DOWNLOAD_URL);
                if (isNullOrEmpty(url)) {
                    url = stream.getString(FILE_URL);
                }'''
assert a_old in s, 'A missing'
s = s.replace(a_old, a_new, 1)

b_old = '''                final String idSuffix = !isNullOrEmpty(stream.getString(FILE_URL))
                        ? FILE_URL : FILE_DOWNLOAD_URL;'''
b_new = '''                final String idSuffix = !isNullOrEmpty(stream.getString(FILE_DOWNLOAD_URL))
                        ? FILE_DOWNLOAD_URL : FILE_URL;'''
assert b_old in s, 'B missing'
s = s.replace(b_old, b_new, 1)

c_old = '''        final String streamUrl = FILE_DOWNLOAD_URL.equals(idSuffix)
                ? JsonUtils.getString(streamJsonObject, FILE_URL)
                : url;'''
c_new = '''        final String streamUrl = url;'''
assert c_old in s, 'C missing'
s = s.replace(c_old, c_new, 1)

d1_old = '''        // Second progressive fallback: the instance-served download URL
        final String rawDownloadUrl = streamJsonObject.getString(FILE_DOWNLOAD_URL);
        final String downloadUrl = isNullOrEmpty(rawDownloadUrl)
                ? null : absoluteUrl(rawDownloadUrl);
        if (!isNullOrEmpty(downloadUrl) && !downloadUrl.equals(url)) {
            audioStreams.add(new AudioStream.Builder()
                    .setId(id + "-" + FILE_DOWNLOAD_URL + "-" + DeliveryMethod.PROGRESSIVE_HTTP)
                    .setContent(downloadUrl, true)
                    .setMediaFormat(format)
                    .setAverageBitrate(UNKNOWN_BITRATE)
                    .build());
        }'''
d1_new = '''        // Single progressive audio stream: the chosen URL is already the instance-served
        // download URL when the instance exposes one'''
assert d1_old in s, 'D1 missing'
s = s.replace(d1_old, d1_new, 1)

d2_old = '''        // Second progressive fallback: the instance-served download URL, used when the
        // absolute fileUrl is rejected (some instances store media on a CDN that answers 403)
        final String rawDownloadUrl = streamJsonObject.getString(FILE_DOWNLOAD_URL);
        final String downloadUrl = isNullOrEmpty(rawDownloadUrl)
                ? null : absoluteUrl(rawDownloadUrl);
        if (!isNullOrEmpty(downloadUrl) && !downloadUrl.equals(url)) {
            streamList.add(new VideoStream.Builder()
                    .setId(id + "-" + FILE_DOWNLOAD_URL + "-" + DeliveryMethod.PROGRESSIVE_HTTP)
                    .setContent(downloadUrl, true)
                    .setIsVideoOnly(isVideoOnly)
                    .setResolution(resolution)
                    .setMediaFormat(format)
                    .build());
        }'''
d2_new = '''        // Single progressive video stream: the chosen URL is already the instance-served
        // download URL when the instance exposes one'''
assert d2_old in s, 'D2 missing'
s = s.replace(d2_old, d2_new, 1)

guard_old = '''        // Then add HLS streams
        if (!isNullOrEmpty(playlistUrl)) {'''
guard_new = '''        // Then add HLS streams
        if (!isNullOrEmpty(playlistUrl) && isOnInstanceHost(playlistUrl)) {'''
assert s.count(guard_old) == 2, 'E count ' + str(s.count(guard_old))
s = s.replace(guard_old, guard_new)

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
print('patched OK')
