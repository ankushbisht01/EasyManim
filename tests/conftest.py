def pytest_addoption(parser):
    parser.addoption(
        "--set_test",
        action="store_true",
        default=False,
        help="Update control data for graphical frames tests.",
    )
    parser.addoption(
        "--show_diff",
        action="store_true",
        default=False,
        help="Show a visual difference if graphical tests fail.",
    )
