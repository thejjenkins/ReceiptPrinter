import importlib.util


def test_usb_backend_is_installed_with_the_package() -> None:
    # python-escpos only talks USB with its [usb] extra (pyusb). Without it every
    # print fails as "offline" on the Pi while all other tests stay green.
    assert importlib.util.find_spec("usb") is not None
