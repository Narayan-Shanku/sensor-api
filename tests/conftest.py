import os
os.environ["DATABASE_URL"] = "sqlite:///./test.db"

import pytest
from fastapi.testclient import TestClient
import main


@pytest.fixture
def client():
    main.Base.metadata.drop_all(main.engine)
    main.Base.metadata.create_all(main.engine)
    return TestClient(main.app)
