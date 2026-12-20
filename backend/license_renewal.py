
from offline_license import create_license


def renew_license(student_id, internet_available=False):
    if not internet_available:
        return {
            "success": False,
            "message": "Internet connection required for renewal."
        }

    license_data = create_license(student_id)

    return {
        "success": True,
        "message": "Offline licence renewed successfully!",
        "expiry_date": license_data["expiry_date"]
    }


if __name__ == "__main__":
    result = renew_license(
        "student@edustream.com",
        internet_available=True
    )

    print(result)
