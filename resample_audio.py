import os
import soundfile as sf
import resampy

TARGET_SR = 16000
AUDIO_EXTENSIONS = [".wav", ".mp3", ".flac", ".ogg"]

# Change this to the root directory you want to search
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))


def is_audio_file(filename):
    return any(filename.lower().endswith(ext) for ext in AUDIO_EXTENSIONS)


def resample_audio_file(filepath, target_sr=TARGET_SR):
    try:
        data, sr = sf.read(filepath)
        if sr != target_sr:
            data_resampled = resampy.resample(data, sr, target_sr)
            sf.write(filepath, data_resampled, target_sr)
            print(f"Resampled: {filepath} ({sr} -> {target_sr})")
        else:
            print(f"Already {target_sr} Hz: {filepath}")
    except Exception as e:
        print(f"Error processing {filepath}: {e}")


def resample_all_audio(root_dir):
    for dirpath, _, filenames in os.walk(root_dir):
        for filename in filenames:
            if is_audio_file(filename):
                filepath = os.path.join(dirpath, filename)
                resample_audio_file(filepath)


if __name__ == "__main__":
    resample_all_audio(ROOT_DIR)
    print("Done.")
