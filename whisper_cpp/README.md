# Home Assistant App: Whisper.cpp Tuned

![Supports amd64 architecture](https://img.shields.io/badge/amd64-yes-green.svg)

Fast local speech-to-text for Assist on the CPU, over the Wyoming protocol.

- Models trained for short German commands, in five sizes. For other languages, the original Whisper models
- A tuned whisper.cpp: with the same trained model, a command takes 0.57 instead of 1.38 seconds
- A noise filter against text that Whisper invents for noise, music and silence
- Nothing leaves your network. Only the model is downloaded once from Hugging Face

The German models are for non-commercial use only. See the documentation for details.
