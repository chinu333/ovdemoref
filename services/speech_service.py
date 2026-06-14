import os
import logging
import base64
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)


def speech_to_text(audio_data: bytes) -> str:
    """Convert speech audio to text using Azure Speech Service."""
    key = os.getenv("AZURE_SPEECH_KEY", "")
    region = os.getenv("AZURE_SPEECH_REGION", "eastus")

    if not key or key == "your-azure-speech-key":
        logger.warning("Azure Speech key not configured. Returning mock transcription.")
        return "[Voice input received — Azure Speech not configured. Please type your query.]"

    try:
        import azure.cognitiveservices.speech as speechsdk
        speech_config = speechsdk.SpeechConfig(subscription=key, region=region)
        speech_config.speech_recognition_language = "en-US"

        stream = speechsdk.audio.PushAudioInputStream()
        stream.write(audio_data)
        stream.close()

        audio_config = speechsdk.audio.AudioConfig(stream=stream)
        recognizer = speechsdk.SpeechRecognizer(speech_config=speech_config, audio_config=audio_config)
        result = recognizer.recognize_once()

        if result.reason == speechsdk.ResultReason.RecognizedSpeech:
            return result.text
        elif result.reason == speechsdk.ResultReason.NoMatch:
            return "[No speech recognized. Please try again.]"
        else:
            return f"[Speech recognition error: {result.reason}]"
    except Exception as e:
        logger.error(f"Speech-to-text error: {e}")
        return f"[Speech service error: {str(e)}]"


def text_to_speech(text: str) -> bytes:
    """Convert text to speech audio using Azure Speech Service. Returns WAV bytes."""
    key = os.getenv("AZURE_SPEECH_KEY", "")
    region = os.getenv("AZURE_SPEECH_REGION", "eastus")

    if not key or key == "your-azure-speech-key":
        logger.warning("Azure Speech key not configured.")
        return b""

    try:
        import azure.cognitiveservices.speech as speechsdk
        speech_config = speechsdk.SpeechConfig(subscription=key, region=region)
        speech_config.speech_synthesis_voice_name = "en-US-JennyNeural"
        speech_config.set_speech_synthesis_output_format(
            speechsdk.SpeechSynthesisOutputFormat.Audio16Khz32KBitRateMonoMp3
        )

        synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config, audio_config=None)
        result = synthesizer.speak_text_async(text).get()

        if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
            return result.audio_data
        return b""
    except Exception as e:
        logger.error(f"Text-to-speech error: {e}")
        return b""
