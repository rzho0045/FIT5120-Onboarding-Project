# UrbanEase Security Plan

## 1. Purpose and Scope

This Security Plan documents the cybersecurity considerations for the UrbanEase onboarding prototype.

UrbanEase is a sensory-aware route planning and navigation web application designed to help sensory-sensitive commuters compare pedestrian routes using crowd and environmental sensory information.

The purpose of this plan is to identify security and privacy risks relevant to the implemented system, document the controls already present in the application, and record practical mitigations and future security improvements.

The scope includes:

- Vue.js frontend application
- FastAPI backend and REST APIs
- PostgreSQL/PostGIS database
- Data processing pipeline
- OpenRouteService integration
- Application configuration and secret management
- Deployment communication
- User journey and navigation data
- Security and privacy considerations relevant to the onboarding prototype

This plan focuses on controls appropriate to the scope and limited development timeframe of the onboarding project.

---

## 2. Key Assets to Protect

The following assets were identified as relevant to the security of UrbanEase:

| Asset | Why it requires protection |

| Database connection credentials | Provide access to the PostgreSQL/PostGIS database |
| OpenRouteService API key | Allows use of the external routing service |
| Backend API | Processes route, navigation and database requests |
| Database | Contains processed sensory information, locations, journeys and route information |
| Journey information | May contain user-selected origin, destination and preferences |
| Application source code | Contains application logic and configuration structure |
| Data integrity | Incorrect sensory or routing information may lead to misleading recommendations |
| Deployed application | Must remain available and behave reliably during user interaction and assessment |

---

## 3. Implemented Security Controls

The final UrbanEase build was reviewed to identify security controls that are already implemented in the application. The following controls were confirmed in the project code and deployment configuration.

### 3.1 Secret and Configuration Management

- Database credentials are loaded using environment variables rather than being hard-coded in the application.
- The OpenRouteService API key is stored on the backend and is not exposed to the frontend.
- `.env` files are excluded from Git through `.gitignore`.
- Example environment files are provided without real credentials.
- Environment-specific configuration is used for deployment settings.

### 3.2 Backend Input Validation

- FastAPI uses Pydantic schemas to validate incoming API requests.
- Required fields, data types, coordinate ranges and supported option values are validated before processing.
- Invalid requests can therefore be rejected before reaching application or database logic.

### 3.3 Database Security

- The frontend does not connect directly to PostgreSQL/PostGIS.
- Database access is performed through the FastAPI backend.
- SQL queries use parameterised values rather than directly concatenating user-controlled input.
- PostGIS spatial queries are performed through the backend repository layer.
- Database credentials are not included in frontend source code.

### 3.4 API and Application Security

- Cross-Origin Resource Sharing (CORS) is configured by the backend using allowed origins.
- Centralised error handling is implemented to provide controlled API responses.
- Internal application errors are not intentionally returned to users as detailed stack traces.
- The backend separates API routes, services and repository/database operations to reduce direct coupling between external input and database access.

### 3.5 Frontend Security

- User-provided application data is rendered through Vue components.
- No use of unsafe HTML rendering mechanisms such as `v-html`, `innerHTML`, `eval()` or `document.write()` was identified during the security review.
- Database credentials and OpenRouteService credentials are not stored in the frontend.
- Client-side journey state uses session-based browser storage rather than permanent account storage.

### 3.6 Secure Communication and Deployment

- The deployed web application is intended to be accessed through HTTPS.
- Frontend-to-backend communication uses REST APIs over HTTPS in the deployed environment.
- Deployment configuration separates frontend, backend and environment-specific secrets.

### 3.7 Secure Development Practices

- Git is used to track application changes.
- GitHub Actions provides automated backend testing and frontend testing/build verification.
- Example configuration files are supplied to support reproducible deployment without exposing production secrets.
- Security-relevant configuration and application controls were reviewed as part of the onboarding cybersecurity work.

---

## 4. Security Risk Register

The following risks were identified based on the UrbanEase architecture, implemented application and onboarding deployment environment.

| ID | Security Risk | Likelihood | Impact | Existing Controls | Recommended Mitigation | Residual Risk |

| R1 | Exposure of database credentials or external API keys | Medium | High | Environment variables, `.env` excluded from Git, backend-only API key usage | Continue using environment-based secrets and rotate credentials if exposure is suspected | Low-Medium |
| R2 | SQL injection through user-controlled API input | Low | High | Pydantic validation and parameterised PostgreSQL queries | Continue using parameterised queries and avoid constructing SQL directly from user input | Low |
| R3 | Cross-Site Scripting (XSS) through application input | Low | Medium | Vue's standard rendering behaviour and no identified unsafe HTML rendering mechanisms | Continue avoiding `v-html`, `innerHTML` and untrusted HTML content | Low |
| R4 | Excessive or automated requests to public API endpoints | Medium | Medium | Backend validation and controlled API architecture | Introduce API rate limiting or gateway-level protection for a production deployment | Medium |
| R5 | Unauthorized access to the PostgreSQL/PostGIS database | Low-Medium | High | Database is accessed through the backend and credentials are not exposed to the frontend | Apply least-privilege database permissions and periodically review credentials and access configuration | Low-Medium |
| R6 | Incorrect CORS or deployment configuration exposing backend services unnecessarily | Medium | Medium | Backend supports configured allowed origins and environment-specific configuration | Restrict production CORS origins to the deployed frontend and review deployment configuration before release | Low |
| R7 | Journey information such as origin, destination or preferences being retained longer than necessary | Medium | Medium | Application access is through the backend and no user account/profile system is implemented | Define an appropriate data-retention period and minimise stored journey information in future versions | Medium |
| R8 | Outdated, incomplete or incorrect sensory data producing misleading route recommendations | Medium | Medium-High | Sensory information is sourced from structured datasets and data availability is represented in the application | Clearly disclose dataset limitations, validate imported data and avoid presenting snapshot data as guaranteed real-time information | Medium |
| R9 | Vulnerabilities introduced through third-party libraries or external services | Medium | Medium | Dependency files are version-controlled and automated CI testing is configured | Regularly review/update dependencies and monitor important security advisories in future iterations | Medium |
| R10 | External routing service failure or misuse affecting route availability | Medium | Medium | OpenRouteService access is handled through the backend and application error handling is implemented | Add stronger service-failure handling, monitoring and request limits for a production system | Medium |

### Risk Treatment Approach

For the onboarding prototype, security treatment prioritises risks that could directly affect application integrity, data confidentiality, user privacy and the reliability of the mentor demonstration.

Controls that require significant production infrastructure, such as Web Application Firewalls, advanced monitoring, enterprise identity management and dedicated API gateways, are considered future improvements rather than mandatory controls for the limited onboarding build.

---

## 5. Data Privacy and Ethical Considerations

UrbanEase is an onboarding prototype that uses public urban datasets to support sensory-aware route planning. Although the system does not use a user-account system, it processes journey information such as selected origin, destination, route preferences and navigation state.

### 5.1 Data Minimisation

Only information required to support route planning and navigation should be collected and processed.

The current application does not require users to create personal accounts or provide names, email addresses, payment details or other direct identity information.

Journey-related information should not be retained longer than necessary for the operation of the prototype.

### 5.2 Location and Journey Privacy

Origin, destination and route information may reveal sensitive information about a user's movements or travel patterns.

For this reason:

- database access is restricted to the backend application;
- journey information should not be exposed through frontend credentials or public database access;
- unnecessary collection of location information should be avoided; and
- future versions should define and enforce a clear data-retention and deletion policy.

### 5.3 Public Dataset Use

The sensory and pedestrian information used by UrbanEase is derived from public datasets rather than personal surveillance data collected directly from individual users.

The application should clearly distinguish dataset-backed sensory information from guaranteed real-time conditions.

### 5.4 Ethical Presentation of Recommendations

UrbanEase provides route recommendations intended to assist sensory-sensitive commuters, but the recommendations should not be represented as guarantees of safety or comfort.

Sensory experience differs between individuals, and dataset limitations may affect route ratings. The system should therefore communicate sensory information as decision-support information rather than an absolute judgement about whether a route is safe for every user.

### 5.5 Accessibility and Inclusive Design

Because UrbanEase is intended to support sensory-sensitive users, accessibility and clear communication are important ethical considerations.

Interfaces, labels, warnings and route information should be understandable and should avoid misleading or overly technical language wherever possible.

---

## 6. Security Verification

A lightweight security review was performed against the final UrbanEase onboarding build. The purpose of this review was to verify that appropriate baseline security controls were present and to identify security considerations relevant to the limited onboarding scope.

This review focused on source code, configuration, data access and deployment-related security rather than a formal penetration test.

| Security Check | Verification / Evidence | Status |

| Secret management | Application credentials are obtained through environment variables and example environment files contain placeholders rather than production secrets | Verified |
| Git secret protection | `.env` files and local secret files are excluded through `.gitignore` configuration | Verified |
| Frontend credential exposure | Database credentials and the OpenRouteService API key are not included in frontend application code | Verified |
| Server-side input validation | FastAPI request models use Pydantic validation for request fields, data types and supported values | Verified |
| SQL injection protection | Database operations use parameterised PostgreSQL queries rather than directly concatenating user-controlled input | Verified |
| Database access architecture | PostgreSQL/PostGIS is accessed through the FastAPI backend rather than directly from the browser | Verified |
| CORS configuration | Backend CORS origins are configuration-controlled rather than using unrestricted application logic | Verified |
| Error handling | Centralised backend error handling is implemented to prevent unnecessary internal exception details being intentionally exposed to users | Verified |
| XSS-related code review | No use of identified unsafe rendering mechanisms such as `v-html`, `innerHTML`, `eval()` or `document.write()` was found during the frontend review | Verified |
| External API credential handling | OpenRouteService requests are made from the backend so the API credential is not exposed directly to browser users | Verified |
| Automated development checks | GitHub Actions configuration contains backend and frontend automated verification steps | Verified |
| HTTPS communication | The deployed application is intended to use HTTPS through the hosting platform | Deployment verification |
| API abuse protection | Dedicated API rate limiting is not currently implemented | Future improvement |
| Journey data retention | Journey information may be persisted for application functionality and no formal automated retention/deletion policy is currently defined | Future improvement |

### 6.1 Review Outcome

During the security review, I found that the onboarding build already had several useful baseline controls, especially around secret management, input validation, database access and error handling.

Based on this lightweight review, I did not identify any critical issue that required a major code change before the onboarding demonstration.

The review also identified areas that would require stronger controls in a production deployment, including API rate limiting, formal data-retention controls, enhanced security monitoring and ongoing dependency management.

---

## 7. Known Limitations and Future Security Improvements

UrbanEase was developed as a time-limited onboarding prototype rather than a production-grade public navigation platform. The following security limitations were identified during the review and should be considered in future iterations.

| Area | Current Limitation | Future Security Improvement |

| API protection | Dedicated request rate limiting is not implemented | Introduce per-client/API rate limiting or gateway-level protection to reduce automated abuse and external routing-service exhaustion |
| Journey data retention | Journey and route information may remain stored after it is no longer required | Define and enforce a retention period and automatically remove expired journey/navigation records |
| Location privacy | Origin, destination and navigation information can be sensitive | Minimise stored location information and avoid retaining precise location data longer than necessary |
| Database permissions | Application security currently relies partly on deployment/database configuration | Apply and periodically review least-privilege database credentials and permissions |
| Dependency security | Third-party Python and JavaScript libraries are used throughout the system | Introduce routine dependency vulnerability scanning and controlled dependency updates |
| Monitoring | Advanced security monitoring and alerting are outside the onboarding scope | Add centralised application/security logging and alerts for suspicious activity in a production environment |
| CORS configuration | Correct protection depends on deployment configuration | Restrict production CORS configuration to the exact trusted frontend origin |
| External routing service | Availability and quota depend on an external provider | Apply request controls, monitoring and graceful failure handling for production use |
| Input restrictions | General validation exists, but stronger application-specific validation can be added | Enforce supported geographic boundaries and other business rules server-side before external service calls |
| Data accuracy | Sensory recommendations depend on imported public datasets | Validate data quality and clearly communicate data age, availability and limitations to users |

### 7.1 Future Production Security

If UrbanEase were developed beyond the onboarding prototype, the security design should be expanded to include:

- automated dependency and vulnerability scanning;
- API rate limiting and abuse detection;
- stronger monitoring and audit logging;
- formal data-retention and deletion controls;
- regular review of database and API credentials;
- application-specific geographic and business-rule validation;
- security testing as part of each development iteration; and
- periodic review of privacy risks associated with location and journey information.

These controls would be useful if UrbanEase was developed further, but they were outside the scope and timeframe of the onboarding build.

---

## 8. Conclusion

The UrbanEase onboarding build includes baseline security controls appropriate to its prototype scope, including environment-based secret management, server-side request validation, parameterised database access, controlled backend error handling, CORS configuration, backend-only database and external API access, and automated development checks.

The security review also identified limitations that would require stronger controls if UrbanEase were developed into a production system, particularly around API abuse protection, journey-data retention, monitoring, dependency security and application-specific input restrictions.

For the onboarding project, the implemented controls and documented risk treatments provide a practical security baseline while recognising the limited development timeframe and demonstration-focused scope.

---

## 9. Version Record

| Version | Date | Description |

| 1.0 | 11 August 2026 | Initial UrbanEase onboarding Security Plan, risk register and security verification documentation |