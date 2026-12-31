import os
import socket

import pytest


@pytest.mark.skipif("INJECTLAB_CONTAINER" not in os.environ, reason="only inside the container")
def test_the_container_has_no_internet():
    for place in (("1.1.1.1", 443), ("8.8.8.8", 53)):
        with pytest.raises(OSError):
            socket.create_connection(place, timeout=2)
