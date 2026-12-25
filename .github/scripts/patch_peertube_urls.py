from pathlib import Path

p = Path('peertube/src/main/java/org/pipepipe/plugin/peertube/extractors/PeertubeStreamExtractor.java')
s = p.read_text(encoding='utf-8')

old_url = '''                String url = stream.getString(FILE_URL);
                if (isNullOrEmpty(url)) {
                    url = stream.getString(FILE_DOWNLOAD_URL);
                }
                if (isNullOrEmpty(url)) {
                    // Not a valid stream URL: skip this entry, keep the others
                    continue;
                }

                final String resolution = JsonUtils.getString(stream, "resolution.label");'''
new_url = '''                String url = stream.getString(FILE_URL);
                if (isNullOrEmpty(url)) {
                    url = stream.getString(FILE_DOWNLOAD_URL);
                }
                if (isNullOrEmpty(url)) {
                    // Not a valid stream URL: skip this entry, keep the others
                    continue;
                }
                url = absoluteUrl(url);

                final String resolution = stream.has("resolution")
                        ? stream.getObject("resolution").getString("label", EMPTY_STRING)
                        : EMPTY_STRING;'''
if old_url in s:
    s = s.replace(old_url, new_url, 1)

s = s.replace('''        final String streamUrl = FILE_DOWNLOAD_URL.equals(idSuffix)
                ? JsonUtils.getString(streamJsonObject, FILE_URL)
                : url;
        return streamUrl.replace("-fragmented." + format, ".m3u8");''',
'''        final String streamUrl = FILE_DOWNLOAD_URL.equals(idSuffix)
                ? JsonUtils.getString(streamJsonObject, FILE_URL)
                : url;
        return absoluteUrl(streamUrl.replace("-fragmented." + format, ".m3u8"));''')

s = s.replace('''        return playlistUrl.replace("master", JsonUtils.getNumber(streamJsonObject,
                RESOLUTION_ID).toString());''',
'''        return absoluteUrl(playlistUrl.replace("master",
                JsonUtils.getNumber(streamJsonObject, RESOLUTION_ID).toString()));''')

# add absoluteUrl helper after getHlsPlaylistUrlFromMasterPlaylist method
marker = '''    private void addNewAudioStream(@Nonnull final JsonObject streamJsonObject,'''
helper = '''    @Nonnull
    private String absoluteUrl(@Nullable final String url) {
        if (isNullOrEmpty(url)) {
            return EMPTY_STRING;
        }
        if (url.startsWith("http://") || url.startsWith("https://")) {
            return url;
        }
        if (url.startsWith("//")) {
            return "https:" + url;
        }
        if (url.startsWith("/")) {
            return baseUrl + url;
        }
        return baseUrl + "/" + url;
    }

'''
if 'private String absoluteUrl(' not in s:
    s = s.replace(marker, helper + marker, 1)

# audio download fallback normalization
s = s.replace('''        final String downloadUrl = streamJsonObject.getString(FILE_DOWNLOAD_URL);
        if (!isNullOrEmpty(downloadUrl) && !downloadUrl.equals(url)) {
            audioStreams.add(new AudioStream.Builder()
                    .setId(id + "-" + FILE_DOWNLOAD_URL + "-" + DeliveryMethod.PROGRESSIVE_HTTP)
                    .setContent(downloadUrl, true)''',
'''        final String rawDownloadUrl = streamJsonObject.getString(FILE_DOWNLOAD_URL);
        final String downloadUrl = isNullOrEmpty(rawDownloadUrl)
                ? null : absoluteUrl(rawDownloadUrl);
        if (!isNullOrEmpty(downloadUrl) && !downloadUrl.equals(url)) {
            audioStreams.add(new AudioStream.Builder()
                    .setId(id + "-" + FILE_DOWNLOAD_URL + "-" + DeliveryMethod.PROGRESSIVE_HTTP)
                    .setContent(downloadUrl, true)''')

# video download fallback normalization
s = s.replace('''        final String downloadUrl = streamJsonObject.getString(FILE_DOWNLOAD_URL);
        if (!isNullOrEmpty(downloadUrl) && !downloadUrl.equals(url)) {
            streamList.add(new VideoStream.Builder()
                    .setId(id + "-" + FILE_DOWNLOAD_URL + "-" + DeliveryMethod.PROGRESSIVE_HTTP)
                    .setContent(downloadUrl, true)''',
'''        final String rawDownloadUrl = streamJsonObject.getString(FILE_DOWNLOAD_URL);
        final String downloadUrl = isNullOrEmpty(rawDownloadUrl)
                ? null : absoluteUrl(rawDownloadUrl);
        if (!isNullOrEmpty(downloadUrl) && !downloadUrl.equals(url)) {
            streamList.add(new VideoStream.Builder()
                    .setId(id + "-" + FILE_DOWNLOAD_URL + "-" + DeliveryMethod.PROGRESSIVE_HTTP)
                    .setContent(downloadUrl, true)''')

# manifestUrl normalization in audio + video HLS builders
s = s.replace('.setManifestUrl(playlistUrl)', '.setManifestUrl(absoluteUrl(playlistUrl))')

# HLS URL from playlist in getStreams loop
s = s.replace('getStreamsFromArray(playlist.getArray(FILES), playlist.getString(PLAYLIST_URL));',
              'getStreamsFromArray(playlist.getArray(FILES), absoluteUrl(playlist.getString(PLAYLIST_URL)));')

# live stream playlist url absolute
s = s.replace('.setContent(stream.getString(PLAYLIST_URL, EMPTY_STRING), true)',
              '.setContent(absoluteUrl(stream.getString(PLAYLIST_URL, EMPTY_STRING)), true)')

# getHlsUrl absolute
s = s.replace('''                    final String playlistUrl = ((JsonObject) o).getString(PLAYLIST_URL);
                    if (!isNullOrEmpty(playlistUrl)) {
                        return playlistUrl;
                    }''',
'''                    final String playlistUrl = ((JsonObject) o).getString(PLAYLIST_URL);
                    if (!isNullOrEmpty(playlistUrl)) {
                        return absoluteUrl(playlistUrl);
                    }''')

# A null/empty resolution label used in ids stays safe; ensure absoluteUrl exists
assert 'private String absoluteUrl(' in s
p.write_text(s, encoding='utf-8')
print('patched PeerTube URLs and muxed stream fallbacks')
