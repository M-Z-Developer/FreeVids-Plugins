from pathlib import Path

# 1) Thumbnails: for live streams the thumbnailPath may point to a file that does not exist,
# while the preview image does. Use the preview first/only in that case.
h = Path('peertube/src/main/java/org/pipepipe/plugin/peertube/PeertubeParsingHelper.java')
s = h.read_text(encoding='utf-8')

old = '''        if (!Utils.isBlank(thumbnailUrl)) {
            images.add(new Image(thumbnailUrl, Image.HEIGHT_UNKNOWN,
                    Image.WIDTH_UNKNOWN, Image.ResolutionLevel.LOW));
        }

        String previewUrl = playlistOrVideoItemObject.getString("previewFileUrl");'''
new = '''        String previewUrl = playlistOrVideoItemObject.getString("previewFileUrl");'''
assert old in s, 'thumb block missing'
s = s.replace(old, new, 1)

old2 = '''        if (!Utils.isBlank(previewUrl)) {
            images.add(new Image(previewUrl, Image.HEIGHT_UNKNOWN,
                    Image.WIDTH_UNKNOWN, Image.ResolutionLevel.MEDIUM));
        }

        return Collections.unmodifiableList(images);'''
new2 = '''        final boolean isLive = playlistOrVideoItemObject.getBoolean("isLive", false);
        // A live stream often has a thumbnailPath whose file was never generated, while its
        // previewPath is valid; put the preview first in that case so it is the one picked.
        if (!Utils.isBlank(previewUrl) && (isLive || Utils.isBlank(thumbnailUrl))) {
            images.add(new Image(previewUrl, Image.HEIGHT_UNKNOWN,
                    Image.WIDTH_UNKNOWN, Image.ResolutionLevel.MEDIUM));
        }
        if (!Utils.isBlank(thumbnailUrl) && !(isLive && !Utils.isBlank(previewUrl))) {
            images.add(new Image(thumbnailUrl, Image.HEIGHT_UNKNOWN,
                    Image.WIDTH_UNKNOWN, Image.ResolutionLevel.LOW));
        }
        if (!Utils.isBlank(previewUrl) && !isLive) {
            images.add(new Image(previewUrl, Image.HEIGHT_UNKNOWN,
                    Image.WIDTH_UNKNOWN, Image.ResolutionLevel.MEDIUM));
        }

        return Collections.unmodifiableList(images);'''
assert old2 in s, 'preview block missing'
s = s.replace(old2, new2, 1)
h.write_text(s, encoding='utf-8')

# 2) Audio: audio-only fragments are AAC in MP4; expose as M4A.
e = Path('peertube/src/main/java/org/pipepipe/plugin/peertube/extractors/PeertubeStreamExtractor.java')
t = e.read_text(encoding='utf-8')
aw = '''        final String extension = url.substring(url.lastIndexOf(".") + 1);
        final MediaFormat format = MediaFormat.getFromSuffix(extension);
        final String id = resolution + "-" + extension;

        // Add progressive HTTP streams first
        audioStreams.add(new AudioStream.Builder()'''
aw_new = '''        final String extension = url.substring(url.lastIndexOf(".") + 1);
        MediaFormat audioFormat = MediaFormat.getFromSuffix(extension);
        if (audioFormat == MediaFormat.MPEG_4) {
            // The separated audio track of these instances is AAC inside MP4 (fragmented);
            // present it as M4A so players and downloaders treat it as audio.
            audioFormat = MediaFormat.M4A;
        }
        final MediaFormat format = audioFormat;
        final String id = resolution + "-" + extension;

        // Add progressive HTTP streams first
        audioStreams.add(new AudioStream.Builder()'''
assert aw in t, 'audio block missing'
t = t.replace(aw, aw_new, 1)
e.write_text(t, encoding='utf-8')
print('patch8 OK')
