# User Acceptance Testing (UAT) Plan — P10.7.2

## Scope

Validate the Migration Intelligence Platform meets functional and operational requirements before production release.

## Test Scenarios

### 1. Authentication & Authorization

| ID     | Scenario                                | Expected Result                        |
| ------ | --------------------------------------- | -------------------------------------- |
| UAT-01 | Login as admin                          | Successful login, admin role returned  |
| UAT-02 | Login as viewer                         | Successful login, viewer role returned |
| UAT-03 | Access protected endpoint without token | 401 Unauthorized                       |
| UAT-04 | Access admin endpoint as viewer         | 403 Forbidden                          |
| UAT-05 | Access admin endpoint as admin          | 200 Success                            |

### 2. Project Management

| ID     | Scenario                      | Expected Result                       |
| ------ | ----------------------------- | ------------------------------------- |
| UAT-06 | Create a new project          | Project created with status "created" |
| UAT-07 | View project details          | All project fields returned correctly |
| UAT-08 | Update project properties     | Changes persisted and reflected       |
| UAT-09 | Delete a project              | Project removed                       |
| UAT-10 | List projects with pagination | Paginated results returned            |

### 3. Project Lifecycle

| ID     | Scenario                     | Expected Result                   |
| ------ | ---------------------------- | --------------------------------- |
| UAT-11 | Transition project to active | Status changes to "active"        |
| UAT-12 | Transition to invalid state  | 400 error with INVALID_TRANSITION |
| UAT-13 | Archive active project       | Status changes to "archived"      |
| UAT-14 | View transition history      | History log returned              |

### 4. Configuration

| ID     | Scenario                     | Expected Result         |
| ------ | ---------------------------- | ----------------------- |
| UAT-15 | Create project configuration | Configuration saved     |
| UAT-16 | Update configuration         | New values persisted    |
| UAT-17 | Retrieve configuration       | Correct values returned |

### 5. Reporting

| ID     | Scenario                   | Expected Result                        |
| ------ | -------------------------- | -------------------------------------- |
| UAT-18 | Create a new report        | Report created with status "requested" |
| UAT-19 | List reports for a project | All reports returned                   |
| UAT-20 | View report details        | Full report with sections              |

### 6. Files

| ID     | Scenario               | Expected Result                   |
| ------ | ---------------------- | --------------------------------- |
| UAT-21 | Upload a file          | File stored and metadata returned |
| UAT-22 | Retrieve file metadata | Correct file info returned        |
| UAT-23 | Delete a file          | File removed                      |

### 7. Audit

| ID     | Scenario                 | Expected Result        |
| ------ | ------------------------ | ---------------------- |
| UAT-24 | View audit logs (admin)  | Audit entries returned |
| UAT-25 | View audit logs (viewer) | 403 Forbidden          |

## Test Execution

1. Run automated tests: `python -m pytest tests/ -v`
2. Execute manual UAT scenarios against staging environment
3. Record results in the UAT log
4. Escalate any failures to development team

## Exit Criteria

- All critical UAT scenarios pass
- No P0 or P1 defects open
- Stakeholder sign-off obtained
