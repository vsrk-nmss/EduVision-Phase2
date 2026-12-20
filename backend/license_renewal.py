from offline_license import create_license


def renew_license(student_id, internet_available=False, device_id=None):
    if not internet_available:
        return {
            "success": False,
            "message": "Internet connection required for renewal."
        }

    if not device_id:
        return {
            "success": False,
            "message": "Device ID is required."
        }

    license_data = create_license(student_id, device_id)

    return {
        "success": True,
        "message": "Offline licence renewed successfully!",
        "expiry_date": license_data["expiry_date"]
    }