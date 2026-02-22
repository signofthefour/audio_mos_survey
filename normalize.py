import json
import os
from pathlib import Path
import numpy as np
from pydub import AudioSegment
import torch
import torchaudio
from torchaudio.transforms import Resample

INPUT_JSON = "data.json"  # Input JSON file
OUTPUT_JSON = "normalized_data.json"  # Output JSON with normalized paths
OUTPUT_DIR = "normalized_audio"  # Directory for normalized audio files
TARGET_RMS = -20  # Target RMS in dBFS (common for speech audio)
TARGET_SR = 16000  # Target sample rate


def get_rms(audio):
    """Calculate RMS of an audio segment in dBFS."""
    samples = np.array(audio.get_array_of_samples())
    if len(samples) == 0:
        return -float("inf")
    rms = np.sqrt(np.mean(samples.astype(float) ** 2))
    if rms == 0:
        return -float("inf")
    return 20 * np.log10(rms / (2 ** (audio.sample_width * 8 - 1)))


def resample_to_16k(input_path, tmp_path):
    """Resample audio file to 16kHz and save to tmp_path using torchaudio."""
    try:
        # Ensure output directory for tmp_path exists
        os.makedirs(os.path.dirname(tmp_path), exist_ok=True)
        try:
            waveform, sr = torchaudio.load(input_path)
        except Exception as e:
            print(f"Error loading audio file {input_path}: {e}. Skipping.")
            return False
        if sr != TARGET_SR:
            resampler = Resample(orig_freq=sr, new_freq=TARGET_SR)
            waveform = resampler(waveform)
            torchaudio.save(tmp_path, waveform, TARGET_SR)
            print(f"Resampled: {input_path} ({sr} -> {TARGET_SR})")
        else:
            torchaudio.save(tmp_path, waveform, sr)
        return True
    except Exception as e:
        print(f"Error resampling {input_path}: {e}")
        return False


def normalize_audio(input_path, output_path, target_rms):
    """
    Unified normalization: Resamples and scales RMS entirely in-memory
    before saving to disk.
    """
    try:
        # Step 1: Load and Resample using torchaudio (Robust)
        waveform, sr = torchaudio.load(input_path)

        if sr != TARGET_SR:
            resampler = Resample(orig_freq=sr, new_freq=TARGET_SR)
            waveform = resampler(waveform)

        # Step 2: Convert to Pydub AudioSegment via memory (Faster/Safer)
        # Convert float tensor to 16-bit PCM (int16)
        # We multiply by 32767 to scale the float range [-1, 1] to int16 range
        samples = (waveform.numpy() * 32767).astype(np.int16)

        # Create AudioSegment from the raw array
        audio = AudioSegment(
            samples.tobytes(),
            frame_rate=TARGET_SR,
            sample_width=2,  # 2 bytes = 16 bit
            channels=waveform.shape[0],
        )

        # Step 3: Normalize RMS
        current_rms = get_rms(audio)
        if current_rms != -float("inf"):
            change_in_db = target_rms - current_rms
            audio = audio.apply_gain(change_in_db)

        # Step 4: Save directly to output
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        audio.export(output_path, format="wav")
        print(f"Processed: {output_path} (RMS: {current_rms:.2f} -> {target_rms} dB)")

    except Exception as e:
        print(f"Error processing {input_path}: {e}")


def main():
    # Read JSON file
    try:
        with open(INPUT_JSON, "r") as f:
            data = json.load(f)
    except Exception as e:
        print(f"Error reading {INPUT_JSON}: {e}")
        return

    # Collect all unique .wav file paths
    audio_files = set()
    for entry in data.values():
        for path in entry.values():
            if path.endswith(".wav"):
                audio_files.add(path)

    print(f"Found {len(audio_files)} unique .wav files")

    # Normalize each audio file
    normalized_data = {}
    for entry_key, entry in data.items():
        normalized_entry = {}
        for label, input_path in entry.items():
            if input_path.endswith(".wav"):
                # Create output path in normalized_audio/
                relative_path = input_path.lstrip("/mnt/")  # Remove /mnt/ prefix
                output_path = os.path.join(OUTPUT_DIR, relative_path)
                normalize_audio(input_path, output_path, TARGET_RMS)
                normalized_entry[label] = f"/{output_path}"  # Update path for JSON
            else:
                normalized_entry[label] = input_path
        normalized_data[entry_key] = normalized_entry

    # Save updated JSON with normalized paths
    try:
        with open(OUTPUT_JSON, "w") as f:
            json.dump(normalized_data, f, indent=2)
        print(f"Saved normalized JSON to {OUTPUT_JSON}")
    except Exception as e:
        print(f"Error writing {OUTPUT_JSON}: {e}")


if __name__ == "__main__":
    main()
