# Spec: Account creation via POST /api/auth/register

**Goal:** a new user creates a new user account

**Behaviour**
- Users may send a JSON body containing a username, e-mail address, and password
- On success the response contains a 201 created status code
- If the e-mail is a duplicate the response contains a 409 conflict status code, the JSON body contains "Email already registered"
- If the e-mail is not a valid e-mail address the response contains a 422 unprocessable entity status code, the JSON body contains "Email invalid"
- If the username is a duplicate the response contains a 409 conflict status code, the JSON body contains "Username already taken"
- If the password does not fulfil the criteria the response contains a 422 unprocessable entity status code, the JSON body contains "Password is not secure."
- If one or multiple properties in the JSON body or the JSON body itself is missing, the response contains a 422 unprocessable entity status code, and the JSON body contains "Invalid Body"
- If multiple validation errors occure, the respone should include every error, e.g.:
    "errors": {
    "email": [{"code": "email_invalid", "message": "Email invalid"}],
    "password": [{"code": "password_insecure", "message": "Password is not secure."}]
  }
 

**Constraints**
- username and e-mail address must not be present in the database
- e-mail address has to be a valid e-mail address (minimale plausibilitätsprüfung)
- password has to be at least 12 characters long and has to contain at least one upper and lower case letter and one number

**Done when:**



**Out of scope:** 

**Start from:** 

**Note:**

- Sobald das Projekt in Produktion geht, kann noch einmal darüber nachgedacht werden, falls öffentliche Zugänglichkeit besteht, die Registrierung auf Registrierung durch einen Invite-Code umzustellen, damit nur gewollte Nutzer zugriff bekommen.
- Sobald das Projekt in Produktion geht, kann man auch noch Mail verifizierung hinzufügen.