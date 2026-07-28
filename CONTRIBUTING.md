# Contributing to EasyManim

First off, thank you for considering contributing to EasyManim!

## Getting Started

### 1. Fork and Clone
Fork the repository on GitHub and clone it to your local machine:
```bash
git clone https://github.com/your-username/EasyManim.git
cd EasyManim
```

### 2. Install Development Dependencies
We recommend using a virtual environment (e.g., `venv` or `conda`). Once activated, install the package in editable mode with development dependencies:

```bash
pip install -e ".[dev]"
```

You'll also need the system dependencies for Manim (`ffmpeg`, `libcairo`, etc.). Refer to the official [Manim documentation](https://docs.manim.community/en/stable/installation.html) for your operating system.

### 3. Run Tests
Before making changes, ensure the test suite passes on your machine:
```bash
pytest tests/
```

## Making Changes

- **Create a Branch:** Create a branch for your feature or bug fix (`git checkout -b feature-name`).
- **Code Style:** We use `ruff` for linting and formatting. Run `ruff check .` to ensure your code complies.
- **Type Checking:** We use `mypy` for static type checking. Run `mypy src/` and ensure there are no errors.
- **Add Tests:** If you are adding a new feature or fixing a bug, please add a corresponding test case in the `tests/` directory.

## Submitting a Pull Request

1. Push your branch to your fork.
2. Open a Pull Request against the `main` branch of the `easymanim` repository.
3. Fill out the Pull Request template completely.
4. Ensure all CI checks (GitHub Actions) pass.

## Adding New Domains/Elements
When contributing new domain-specific elements (e.g., in `easymanim.domains`), ensure they:
1. Provide a clear, composable API via `Scene`.
2. Do not mutate global state.
3. Hook properly into the `Scene` adapter for rendering.

Thank you for making EasyManim better!
