# Aurion BIM Project

## Overview
The Aurion BIM project is designed to provide a modular and scalable architecture for building and managing various engines that handle different aspects of Building Information Modeling (BIM). Each engine operates independently and exposes a set of RESTful APIs for interaction.

## Project Structure
The project is organized into the following main components:

- **src/**: Contains the source code for the engines and the orchestrator.
  - **engines/**: Directory containing individual engine implementations.
    - **vesta/**: Implementation of the Vesta engine.
    - **saturno/**: Implementation of the Saturno engine.
    - **vulcano/**: Implementation of the Vulcano engine.
    - **netuno/**: Implementation of the Netuno engine.
    - **jupiter/**: Implementation of the Jupiter engine.
    - **apolo/**: Implementation of the Apolo engine.
    - **flora/**: Implementation of the Flora engine.
    - **naiade/**: Implementation of the Naiade engine.
    - **lares/**: Implementation of the Lares engine.
    - **stadium/**: Implementation of the Stadium engine.
    - **topos/**: Implementation of the Topos engine.
    - **hermes/**: Implementation of the Hermes engine.
    - **mercurio/**: Implementation of the Mercurio engine.
    - **minerva/**: Implementation of the Minerva engine.
  - **orchestrator.py**: Coordinates the engines and manages requests without executing heavy logic.

- **registry.json**: A JSON file that lists all the engines available in the project.

## API Endpoints
Each engine exposes the following API endpoints:
- **GET /health**: Checks the health status of the engine.
- **GET /capabilities**: Lists the capabilities of the engine.
- **POST /jobs/submit**: Submits a job to the engine for processing.
- **GET /jobs/{job_id}**: Retrieves the status and results of a submitted job.

## Artifacts and Reports
Each engine has an `artifacts` folder for storing generated artifacts and an `out` directory containing a `report.json` file that logs execution reports.

## Getting Started
To get started with the Aurion BIM project, clone the repository and navigate to the `src` directory. Each engine can be run independently, and the orchestrator can be used to manage interactions between them.

## Contributing
Contributions to the Aurion BIM project are welcome. Please follow the standard practices for contributing to open-source projects, including forking the repository and submitting pull requests.

## License
This project is licensed under the MIT License. See the LICENSE file for more details.