# Changelog

The format is based on [Keep a Changelog](https://keepachangelog.com/), versions follow [Semantic Versioning](https://semver.org/).

## [0.3.0] - 2026-12-30

### Changed

- **Breaking:** the models are now called `tuned-…` and `original-…`, for example `tuned-turbo-de` instead of `turbo-de` and `original-small` instead of `small`. If you selected a model yourself, select it again after the update. `auto` and `custom` stay the same. The models are unchanged.
- The app appears as **whisper.cpp tuned** instead of **whisper.cpp** in the voice assistants

## [0.2.0] - 2026-12-30

### Added

- Original Whisper models `tiny` and `large-v3`

## [0.1.0] - 2026-12-30

### Added

- Speech-to-text over the Wyoming protocol with a tuned whisper.cpp
- Five German models for short commands, four original models, or your own
- Noise filter
