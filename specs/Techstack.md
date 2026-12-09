# Tech Stack

## Frontend: React

Our main goal is a lean web app that could, in principle, be moved into production quickly. React also lets us port the frontend codebase to React Native later with moderate extra effort, which would make native apps possible as well.

## Backend: Django Ninja + SQLite (can be moved to PostgreSQL for production)

Django Ninja lets us offer a range of API endpoints with little overhead, while still using the Python testing infrastructure we were introduced to in the lecture. SQLite gives us a lightweight database to start with and allows a straightforward migration to PostgreSQL later.

## Test Suite: pytest + mutmut

**Note on testing:**
We mainly plan to test the backend components automatically using pytest and mutmut. We will not write dedicated end-to-end tests for the frontend components; instead, they will be tested manually by people.

## Deployment (Hosting): Docker 

The goal is for our application to be self-hostable within a Docker container later on.