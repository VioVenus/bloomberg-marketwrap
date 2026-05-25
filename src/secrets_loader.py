import os
import base64

def load_storage_state_from_env(env_var_name: str = "BLOOMBERG_STORAGE_STATE", output_path: str = "auth/storage_state.json") -> bool:
    """
    Decodes the base64 encoded storage state from an environment variable
    and saves it to the specified path.
    """
    b64_state = os.environ.get(env_var_name)
    if not b64_state:
        print(f"Environment variable {env_var_name} is not set.")
        return False

    try:
        # Ensure the directory exists
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        # Decode and write
        decoded_state = base64.b64decode(b64_state).decode('utf-8')
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(decoded_state)

        return True
    except Exception as e:
        print(f"Failed to decode storage state: {e}")
        return False
