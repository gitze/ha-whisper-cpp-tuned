# Whisper.cpp Tuned

## Installation

1. Install the app and start it. The first start downloads the model, 540 MB with the default for German. The log shows when it is ready.
2. Home Assistant discovers the app. Go to **Settings** > **Devices & services** and add the discovered **Wyoming Protocol** integration.
3. Go to **Settings** > **Voice assistants**, open your assistant, and select **whisper.cpp tuned** as speech-to-text.

The processor needs AVX2, which Intel and AMD have offered since about 2013 and 2015. In a virtual machine, for example with Proxmox, set the CPU type to `host`. Otherwise the app cannot use the fast instructions and recognition takes many times longer.

## Options

### Model

`auto` selects `tuned-medium-de` for German and `original-small` for every other language. On a slow processor, try `tuned-small-de`.

| Model | Download | Wrong words | Time per command |
| --- | --- | --- | --- |
| `tuned-tiny-de` | 44 MB | 36.0 % / 30.5 % | 0.11 s |
| `tuned-base-de` | 55 MB | 25.8 % / 20.4 % | 0.13 s |
| `tuned-small-de` | 175 MB | 14.0 % / 10.7 % | 0.25 s |
| `tuned-medium-de` | 539 MB | 8.6 % / 6.1 % | 0.6 s |
| `tuned-turbo-de` | 574 MB | 7.1 % / 5.0 % | 0.7 s |
| `original-tiny` | 44 MB | 40.7 % / 31.2 % | not measured |
| `original-base` | 60 MB | 29.9 % / 20.5 % | 0.5 s |
| `original-small` | 190 MB | 15.4 % / 10.1 % | 1.7 s |
| `original-medium` | 539 MB | 9.9 % / 6.1 % | 5.6 s |
| `original-turbo` | 574 MB | 7.5 % / 4.3 % | not measured |
| `original-large-v3` | 1.1 GB | not measured | not measured |

Wrong words: German sentences of Common Voice / FLEURS. These sentences are much harder than typical commands. Time: median of short German commands on an Intel i7-14700 with 6 threads. Slower processors take longer, the log shows how long each of your commands took.

The `original-` models are the Whisper models of OpenAI, for all languages. `original-large-v3` is the largest one and too slow for voice commands on most processors.

The `tuned-` models are trained by this project. Those with `-de` only understand German. They are trained so that they only have to process the length of your sentence. The original models always process a window of 30 seconds, which is why they are slower.

Only the selected model is kept. When you change the model, the old one is deleted after the new one is downloaded and verified.

`custom` uses your own model:

1. Copy a model in ggml format (`.bin`) into the configuration folder of this app, for example with the Samba or the File editor app. It is in `app_configs` or `addon_configs`, in a folder that ends with `_whisper_cpp`.
2. Enter its file name in **Custom model**, for example `my-model.bin`.
3. Leave **Window of the custom model** at 0, unless your model is trained for a shortened window (ACFT).

### Language

The language you speak, for example `de` or `en`. The `tuned-…-de` models need `de`.

### Prompt

A comma-separated list of words that are hard to recognize, for example `Stehlampe, Rollladen, Xaver`. A few names are enough, a long list costs time.

### Threads

`0` uses all CPU cores, but not more than 6. Enter for example `2` to keep cores free for other apps. The limit is usually the memory and not the processor.

### Noise filter

Whisper always wants to write something, even when nobody speaks. The filter returns no text when

- there is no speech in the recording,
- the text only repeats the prompt,
- you use a `tuned-…-de` model and somebody speaks another language, for example on TV.

In rare cases it also drops a real command, mostly a very short or quiet one. Turn it off if this happens to you.

### Save recordings

Off by default. When on, the app keeps the last 500 commands as audio files in `/data/recordings`. **These are recordings of everybody who talks to your assistant.** They stay on your device and are not part of backups. Turning the option off does not delete them, uninstalling the app does.

The log always shows the recognized text.

### Report URL

For your own statistics, for example `http://192.168.1.10:8100/stt`. After each recognition, the app sends `{"stt_ms": 580}` to this address with an HTTP POST, never the text or the audio.

## Network

Home Assistant on the same system needs no port. To use the app from another system, enter a port for `10300/tcp`. The protocol has neither a password nor encryption, so only do this in a network you trust.

## Known limits

- The German models are trained for short commands. Expect more errors with dictation, with strong dialect, and with names.
- Only 64-bit Intel and AMD processors (`amd64`). Not tested on AMD so far.
- One recognition at a time. When two satellites hear something at the same moment, the second one waits.

## Help and bug reports

Open an issue at [github.com/gitze/ha-whisper-cpp-tuned](https://github.com/gitze/ha-whisper-cpp-tuned/issues) and include the log of the app, the model and your processor. The log contains the recognized text, so remove what is private. This is a hobby project, answers can take a while.

## Privacy

Audio is processed on your device. The app only connects to huggingface.co, when it needs a new model.

## Licenses

- This app: MIT License
- Original models of OpenAI (all without `-de`): MIT License
- Models with `-de`: [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/), **not for commercial use**, for example in a business or a paid service
