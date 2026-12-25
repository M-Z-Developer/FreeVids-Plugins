from pathlib import Path

root = Path('peertube/src/main/java/org/pipepipe/plugin/peertube')

# 1) thumbnails: prefer absolute fileUrl / previewFileUrl (PeerTube 8+ with object storage)
hp = root / 'PeertubeParsingHelper.java'
s = hp.read_text(encoding='utf-8')
old_thumb = '''        final String thumbnailPath = playlistOrVideoItemObject.getString("thumbnailPath");
        if (!Utils.isBlank(thumbnailPath)) {
            images.add(new Image(baseUrl + thumbnailPath, Image.HEIGHT_UNKNOWN,
                    Image.WIDTH_UNKNOWN, Image.ResolutionLevel.LOW));
        }

        final String previewPath = playlistOrVideoItemObject.getString("previewPath");
        if (!Utils.isBlank(previewPath)) {
            images.add(new Image(baseUrl + previewPath, Image.HEIGHT_UNKNOWN,
                    Image.WIDTH_UNKNOWN, Image.ResolutionLevel.MEDIUM));
        }'''
new_thumb = '''        // Prefer the absolute URLs of PeerTube 8+ (fileUrl / previewFileUrl), which also work
        // when thumbnails are stored on an external object storage, and fall back to the
        // instance-relative paths used by older instances.
        String thumbnailUrl = playlistOrVideoItemObject.getString("fileUrl");
        if (Utils.isBlank(thumbnailUrl) || !thumbnailUrl.startsWith("http")) {
            thumbnailUrl = null;
            final String thumbnailPath = playlistOrVideoItemObject.getString("thumbnailPath");
            if (!Utils.isBlank(thumbnailPath)) {
                thumbnailUrl = baseUrl + thumbnailPath;
            }
        }
        if (!Utils.isBlank(thumbnailUrl)) {
            images.add(new Image(thumbnailUrl, Image.HEIGHT_UNKNOWN,
                    Image.WIDTH_UNKNOWN, Image.ResolutionLevel.LOW));
        }

        String previewUrl = playlistOrVideoItemObject.getString("previewFileUrl");
        if (Utils.isBlank(previewUrl) || !previewUrl.startsWith("http")) {
            previewUrl = null;
            final String previewPath = playlistOrVideoItemObject.getString("previewPath");
            if (!Utils.isBlank(previewPath)) {
                previewUrl = baseUrl + previewPath;
            }
        }
        if (!Utils.isBlank(previewUrl)) {
            images.add(new Image(previewUrl, Image.HEIGHT_UNKNOWN,
                    Image.WIDTH_UNKNOWN, Image.ResolutionLevel.MEDIUM));
        }'''
if old_thumb not in s:
    raise SystemExit('thumbnails block not found')
hp.write_text(s.replace(old_thumb, new_thumb, 1), encoding='utf-8')
print('patched thumbnails')

# 2) stream extractor fixes
sp = root / 'extractors' / 'PeertubeStreamExtractor.java'
s = sp.read_text(encoding='utf-8')

old_hls = '''        if (getStreamType() == StreamType.VIDEO_STREAM
                && !isNullOrEmpty(json.getObject(FILES))) {
            return json.getObject(FILES).getString(PLAYLIST_URL, EMPTY_STRING);
        }

        return json.getArray(STREAMING_PLAYLISTS).getObject(0).getString(PLAYLIST_URL,
                EMPTY_STRING);'''
new_hls = '''        final JsonArray playlists = json.getArray(STREAMING_PLAYLISTS);
        if (playlists != null) {
            for (final Object o : playlists) {
                if (o instanceof JsonObject) {
                    final String playlistUrl = ((JsonObject) o).getString(PLAYLIST_URL);
                    if (!isNullOrEmpty(playlistUrl)) {
                        return playlistUrl;
                    }
                }
            }
        }

        return EMPTY_STRING;'''
if old_hls not in s:
    raise SystemExit('getHlsUrl block not found')
s = s.replace(old_hls, new_hls, 1)

old_url = '''                // Extract stream version of streams first
                final String url = JsonUtils.getString(stream,
                        stream.has(FILE_URL) ? FILE_URL : FILE_DOWNLOAD_URL);
                if (isNullOrEmpty(url)) {
                    // Not a valid stream URL
                    return;
                }

                final String resolution = JsonUtils.getString(stream, "resolution.label");
                final String idSuffix = stream.has(FILE_URL) ? FILE_URL : FILE_DOWNLOAD_URL;'''
new_url = '''                // Extract stream version of streams first: prefer the absolute fileUrl, then
                // fall back to the instance-relative fileDownloadUrl of older instances
                String url = stream.getString(FILE_URL);
                if (isNullOrEmpty(url)) {
                    url = stream.getString(FILE_DOWNLOAD_URL);
                }
                if (isNullOrEmpty(url)) {
                    // Not a valid stream URL: skip this entry, keep the others
                    continue;
                }

                final String resolution = JsonUtils.getString(stream, "resolution.label");
                final String idSuffix = !isNullOrEmpty(stream.getString(FILE_URL))
                        ? FILE_URL : FILE_DOWNLOAD_URL;'''
if old_url not in s:
    raise SystemExit('stream url block not found')
s = s.replace(old_url, new_url, 1)

# 3) add instance download URL as a second progressive fallback in both stream builders
old_video_add = '''        // Add progressive HTTP streams first
        streamList.add(new VideoStream.Builder()
                .setId(id + "-" + idSuffix + "-" + DeliveryMethod.PROGRESSIVE_HTTP)
                .setContent(url, true)
                .setIsVideoOnly(isVideoOnly)
                .setResolution(resolution)
                .setMediaFormat(format)
                .build());'''
new_video_add = '''        // Add progressive HTTP streams first
        streamList.add(new VideoStream.Builder()
                .setId(id + "-" + idSuffix + "-" + DeliveryMethod.PROGRESSIVE_HTTP)
                .setContent(url, true)
                .setIsVideoOnly(isVideoOnly)
                .setResolution(resolution)
                .setMediaFormat(format)
                .build());

        // Second progressive fallback: the instance-served download URL, used when the
        // absolute fileUrl is rejected (some instances store media on a CDN that answers 403)
        final String downloadUrl = streamJsonObject.getString(FILE_DOWNLOAD_URL);
        if (!isNullOrEmpty(downloadUrl) && !downloadUrl.equals(url)) {
            streamList.add(new VideoStream.Builder()
                    .setId(id + "-" + FILE_DOWNLOAD_URL + "-" + DeliveryMethod.PROGRESSIVE_HTTP)
                    .setContent(downloadUrl, true)
                    .setIsVideoOnly(isVideoOnly)
                    .setResolution(resolution)
                    .setMediaFormat(format)
                    .build());
        }'''
if old_video_add not in s:
    raise SystemExit('video add block not found')
s = s.replace(old_video_add, new_video_add, 1)

old_audio_add = '''        // Add progressive HTTP streams first
        audioStreams.add(new AudioStream.Builder()
                .setId(id + "-" + idSuffix + "-" + DeliveryMethod.PROGRESSIVE_HTTP)
                .setContent(url, true)
                .setMediaFormat(format)
                .setAverageBitrate(UNKNOWN_BITRATE)
                .build());'''
new_audio_add = '''        // Add progressive HTTP streams first
        audioStreams.add(new AudioStream.Builder()
                .setId(id + "-" + idSuffix + "-" + DeliveryMethod.PROGRESSIVE_HTTP)
                .setContent(url, true)
                .setMediaFormat(format)
                .setAverageBitrate(UNKNOWN_BITRATE)
                .build());

        // Second progressive fallback: the instance-served download URL
        final String downloadUrl = streamJsonObject.getString(FILE_DOWNLOAD_URL);
        if (!isNullOrEmpty(downloadUrl) && !downloadUrl.equals(url)) {
            audioStreams.add(new AudioStream.Builder()
                    .setId(id + "-" + FILE_DOWNLOAD_URL + "-" + DeliveryMethod.PROGRESSIVE_HTTP)
                    .setContent(downloadUrl, true)
                    .setMediaFormat(format)
                    .setAverageBitrate(UNKNOWN_BITRATE)
                    .build());
        }'''
if old_audio_add not in s:
    raise SystemExit('audio add block not found')
s = s.replace(old_audio_add, new_audio_add, 1)

sp.write_text(s, encoding='utf-8')
print('patched PeertubeStreamExtractor')
