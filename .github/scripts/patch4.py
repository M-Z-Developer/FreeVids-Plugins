from pathlib import Path

p = Path('peertube/src/main/java/org/pipepipe/plugin/peertube/extractors/PeertubeStreamExtractor.java')
s = p.read_text(encoding='utf-8')

old = '''        final String extension = url.substring(url.lastIndexOf(".") + 1);
        final MediaFormat format = MediaFormat.getFromSuffix(extension);
        final String id = resolution + "-" + extension;'''
new = '''        final String extension = url.substring(url.lastIndexOf(".") + 1);
        MediaFormat fmt = MediaFormat.getFromSuffix(extension);
        // Audio in fragmented MP4 is AAC: expose it as M4A so the downloader and player
        // treat it as an audio file instead of an unknown MPEG-4 video container.
        if (fmt == null || fmt == MediaFormat.MPEG_4) {
            fmt = MediaFormat.M4A;
        }
        final MediaFormat format = fmt;
        final String id = resolution + "-" + extension;'''
assert old in s, 'audio block missing'
s = s.replace(old, new, 1)

old_q = '''    private void addNewAudioStream(@Nonnull final JsonObject streamJsonObject,'''
new_q = '''    @Nonnull
    private Map<String, String> streamHeaders() {
        final Map<String, String> headers = new java.util.HashMap<>();
        headers.put("Referer", baseUrl + "/");
        headers.put("Origin", baseUrl);
        return headers;
    }

    private void addNewAudioStream(@Nonnull final JsonObject streamJsonObject,'''
assert old_q in s, 'audio method missing'
s = s.replace(old_q, new_q, 1)

# add request headers to all built streams
s = s.replace('.setContent(url, true)\n', '.setContent(url, true)\n                .setRequestHeaders(streamHeaders())\n')
s = s.replace('.setContent(downloadUrl, true)\n', '.setContent(downloadUrl, true)\n                .setRequestHeaders(streamHeaders())\n')
s = s.replace('.setContent(hlsStreamUrl, true)\n', '.setContent(hlsStreamUrl, true)\n                .setRequestHeaders(streamHeaders())\n')
s = s.replace('.setContent(absoluteUrl(stream.getString(PLAYLIST_URL, EMPTY_STRING)), true)\n', '.setContent(absoluteUrl(stream.getString(PLAYLIST_URL, EMPTY_STRING)), true)\n                            .setRequestHeaders(streamHeaders())\n')

if 'import java.util.Map;' not in s:
    s = s.replace('import java.util.Locale;', 'import java.util.Locale;\nimport java.util.Map;', 1)

p.write_text(s, encoding='utf-8')
print('patch4 OK')
