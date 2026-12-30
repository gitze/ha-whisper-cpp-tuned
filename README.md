# Whisper.cpp Tuned

A Home Assistant app that turns your voice commands into text, on your own processor and without a cloud. It combines a tuned [whisper.cpp](https://github.com/gitze/whisper.cpp/tree/homeserver) with models trained for short German commands. Other languages use the original Whisper models.

Apps were called add-ons before.

## Install

You need Home Assistant OS and a 64-bit Intel or AMD processor with AVX2.

[![Open your Home Assistant instance and show the add app repository dialog with this repository URL pre-filled.](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fgitze%2Fha-whisper-cpp-tuned)

1. Select the button above. By hand: **Settings** > **Apps** > **Install app**, then **Repositories** in the top-right menu, and add `https://github.com/gitze/ha-whisper-cpp-tuned`.
2. Install **Whisper.cpp Tuned** and start it. The first start downloads the model.
3. Add the discovered **Wyoming Protocol** integration under **Settings** > **Devices & services**.
4. Select **whisper.cpp tuned** as speech-to-text in your voice assistant.

All options are explained in the [documentation](whisper_cpp/DOCS.md).

## Original and tuned

The same size of model, measured with short German commands on an Intel i7-14700 with 6 threads (median):

| Size | Original Whisper | Tuned | Wrong words, original | Wrong words, tuned |
| --- | --- | --- | --- | --- |
| base | 0.5 s | **0.13 s** | 20.5 % | 20.4 % |
| small | 1.7 s | **0.25 s** | 10.1 % | 10.7 % |
| medium | 5.6 s | **0.6 s** | 6.1 % | 6.1 % |

Both columns ran in this app, so the original already profits from the tuned whisper.cpp. Its changes alone cut the time of the trained medium model from 1.38 to 0.57 seconds. Wrong words are from the German test set of FLEURS, with complete sentences that are much harder than commands. More numbers are in the [documentation](whisper_cpp/DOCS.md#model).

## Good to know

- Audio stays on your device. The app only connects to Hugging Face to download a model.
- The German models only compute the length of your sentence. Original Whisper always computes 30 seconds, even for a two-second command.
- Whisper likes to invent text for noise and music. A filter returns nothing instead.
- Every download is checked against a fixed SHA-256 checksum.
- The app needs no extra privileges, no open port, and has its own AppArmor profile.
- The German models are for **non-commercial use only** (CC BY-NC-SA 4.0).

## Help

Something wrong or missing? Open an [issue](https://github.com/gitze/ha-whisper-cpp-tuned/issues) with the log of the app, the model and your processor. The log contains the recognized text, so remove what is private. Please do not attach recordings of other people.

## Development

The app is in [`whisper_cpp`](whisper_cpp), built on the Home Assistant base image. The tests need only Python 3.11 or later:

```bash
python3 -m unittest discover tests
```

For a new version, change `version` in `config.yaml` and add it to `CHANGELOG.md`. GitHub builds the image on every push to `main`.

## Credits

This app exists because of [whisper.cpp](https://github.com/ggml-org/whisper.cpp) by Georgi Gerganov and its contributors, and [Whisper](https://github.com/openai/whisper) by OpenAI. The Wyoming server is based on [wyoming-whisper-api-client](https://github.com/ser/wyoming-whisper-api-client) by ser, the noise filter uses [Silero VAD](https://github.com/snakers4/silero-vad), and the service scripts follow the [Whisper app](https://github.com/home-assistant/app-whisper) of Home Assistant.

## Licence

The code is MIT, see [LICENSE](LICENSE) and [THIRD_PARTY.md](whisper_cpp/rootfs/usr/share/doc/whisper_cpp/THIRD_PARTY.md). The models have their own licences, see the [documentation](whisper_cpp/DOCS.md#licenses). This is a community project, not affiliated with Home Assistant or OpenAI.
