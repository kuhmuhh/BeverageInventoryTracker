# Spec: 

**Goal:**  an existing user logs in with their account


**Behaviour**
 - Users may send a JSON body containing a username or e-mail address, and password
 - On success the response contains a 200 success status code and a Login / JWT session token is generated (how the token is returned to the client needs to be specified in more detail)
 - If the e-mail is not a valid or known e-mail address the response contains a 422 unprocessable entity status code, the JSON body contains "Invalid login credentials"
 - If the username is not a valid or known username the resposne contains a 422 unprocessable entity status code, the JSON body contains "Invalid login credentials"
 - If the password the password is incorrect or empty the response contains a 422 unproccessable entity status code, the JSON body contains "Invalid login credentials"
 - If multiple validation errors occure, the response should only contains a 422 unpreccessable entity status code, the JSON body contains, "Invalid login credentials"


**Constraints**
- If a cookie containing a valid session token is present in the browser, the user should automatically be logged in and redirected to the dashboard page
- e-mail/username and password pair always have to match in order for the request to be successful

**Done when**
- tests/test_auth_login.py covers:
    - Succesful login with 200 status code
    - Invalid/unknown e-mail address with status code 422
    - Invalid/unkonw username with status code 422
    - Invalid password with status code 422
    - Multiple simultaneous validation errors are coupled together as one 422 status code
    - pytest passes with >= 85% coverage on the login modules
    - mutmut runs cleanly on the registration/validation logic without surviving trivial mutants.

**Out of scope:** 




**Start from:** 

- backend/api/auth.py
- backend/tests/test_auth_login.py
