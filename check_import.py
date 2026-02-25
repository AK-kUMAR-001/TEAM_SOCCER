print("Starting check...")
try:
    import teamtrack.motion_model.models.lstm
    print("Import success")
except ImportError as e:
    print(f"Import failed: {e}")
except Exception as e:
    print(f"Other error: {e}")

try:
    from teamtrack.models.lstm import LSTM
    print("Found LSTM in teamtrack.models.lstm")
except ImportError as e:
    print(f"Failed to find LSTM: {e}")
except Exception as e:
    print(f"Other error 2: {e}")
