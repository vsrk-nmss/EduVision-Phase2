
from cryptography.fernet import Fernet
from pathlib import Path


# Generate a secure encryption key
def generate_key():
    key = Fernet.generate_key()

    with open("video_encryption.key", "wb") as key_file:
        key_file.write(key)

    return key


# Load encryption key
def load_key():
    key_path = Path("video_encryption.key")

    if not key_path.exists():
        return generate_key()

    with open(key_path, "rb") as key_file:
        return key_file.read()


# Encrypt downloaded video
def encrypt_video(input_file, output_file):
    key = load_key()
    cipher = Fernet(key)

    with open(input_file, "rb") as video:
        video_data = video.read()

    encrypted_data = cipher.encrypt(video_data)

    with open(output_file, "wb") as encrypted_video:
        encrypted_video.write(encrypted_data)

    return "Video encrypted successfully!"


# Decrypt video for authorized playback
def decrypt_video(input_file, output_file):
    key = load_key()
    cipher = Fernet(key)

    with open(input_file, "rb") as encrypted_video:
        encrypted_data = encrypted_video.read()

    decrypted_data = cipher.decrypt(encrypted_data)

    with open(output_file, "wb") as video:
        video.write(decrypted_data)

    return "Video decrypted successfully!"
