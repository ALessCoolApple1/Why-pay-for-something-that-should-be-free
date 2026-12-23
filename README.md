# Why-pay-for-somthing-free

## Instagram Reels

```
pip install pillow        # ffmpeg must also be installed
python reels/make_reels.py
```

This writes a 1080x1920 video and a caption file for each mod in `index.html` to `reels/out/`.
To use gameplay footage, save it as `reels/clips/<mod-slug>.mp4`
(for example `breakable-map-objects.mp4`). The reel is 12 seconds; longer clips are cut, shorter ones loop.
Clip audio is dropped. Upload the video in Instagram and add music there.

## Feedback

The site's "Send feedback" link opens the form in `.github/ISSUE_TEMPLATE/feedback.yml`.
Replies arrive as GitHub issues. Visitors need a GitHub account.
