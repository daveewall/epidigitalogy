# Epidigitalogy Modern - Project Backlog

## Vision
Complete modernization of the 2013 security monitoring dashboard. Keep the core concepts (event aggregation, hierarchical visualization, time-series tracking) while modernizing everything.

## ✅ Confirmed Requirements (2026-12-20)

### Data Sources
- **Current**: Microsoft Defender, Bitdefender
- **Future**: Plugin architecture for additional AV systems
- **Key Change**: Must blend multiple AV sources into unified master dataset (original used single-source only)

### Target Users
- Help Desk
- Security Analysts  
- Technical Executives

### Deployment
- **Current**: On-premises
- **Future**: Cloud (if successful and other companies want to use it)

### Compliance
- **Current**: HIPAA (3-4 clients)
- **Future**: PCI-DSS (when clients require it)
- **Note**: HIPAA-aware from start, PCI-DSS when needed

### Data Retention
- **Minimum**: 1 year
- **Note**: As long as possible, will handle large data volume later

---

## ✅ Epic 1: Technology Stack Selection
**Status**: ✅ COMPLETED (2026-12-20)

### Decisions Made:
- ✅ **Story 1.1**: Backend Language → **Python with FastAPI**
  - Rationale: Modern async framework, rich security ecosystem, easier hiring than Rust/Go, good for plugin architecture, HIPAA-friendly with mature security libraries

- ✅ **Story 1.2**: Frontend Framework → **React + D3 v7**
  - Rationale: Largest ecosystem for data viz, component model fits plugin architecture, modern UI patterns for technical executives, good D3 v7 integration

- ✅ **Story 1.3**: Database → **PostgreSQL (+ TimescaleDB extension when needed)**
  - Rationale: Production-ready, HIPAA-friendly, scales well, time-series heavy data benefits from TimescaleDB extension, can start simple and optimize later

- ✅ **Story 1.4**: Deployment Strategy → **Docker Compose (local dev + prod)**
  - Rationale: Perfect for on-premises deployment, easy to replicate across client environments, documents entire stack, HIPAA-friendly (you control infrastructure), can migrate to K8s later

---

## 🚧 Epic 2: Data Model & Schema Design
**Status**: 📋 NEXT UP

### Stories:
- [ ] **Story 2.1**: Design modern event schema
  - Original had: VirusEvent, IPSFirewallEvent, DownloadEvent, UserControlEvent - need to generalize
  - Must handle multiple AV sources (Defender + Bitdefender + future plugins)
  - **Question**: What events do Defender and Bitdefender actually produce? Need to understand their data formats.

- [ ] **Story 2.2**: Design host/asset tracking model
  - Original tracked: agentGuid, GroupName, Hostname, OS, LastCheckIn
  - **Question**: How do we identify hosts across different AV systems? Need unified host identity.

- [ ] **Story 2.3**: Design data source abstraction layer
  - Original hardcoded Symantec/Kaseya/KAV - need pluggable source system
  - **NEW REQUIREMENT**: Must blend multiple sources into unified dataset
  - **Question**: What's the plugin interface look like? How do sources register?

- [ ] **Story 2.4**: Migration strategy from MSSQL
  - Will there be historical data to migrate?
  - **Question**: Is there existing data to migrate, or is this a clean start?

---

## 📋 Epic 3: Backend Services
**Status**: 📋 BACKLOG

### Stories:
- [ ] **Story 3.1**: Set up project skeleton
- [ ] **Story 3.2**: Implement data source connectors
  - Microsoft Defender connector
  - Bitdefender connector
  - Plugin architecture for future AV systems
- [ ] **Story 3.3**: Create API endpoints
  - Original had ASMX web services - modernize to REST/GraphQL
- [ ] **Story 3.4**: Add authentication/authorization
  - Original had none - what's needed? (HIPAA implications)

## 📋 Epic 4: Frontend Visualization
**Status**: 📋 BACKLOG

### Stories:
- [ ] **Story 4.1**: Set up frontend build system
- [ ] **Story 4.2**: Migrate D3 visualizations to modern D3
  - Original used D3 v3 - huge API changes in v4+
- [ ] **Story 4.3**: Implement modern chart types
  - Time-series, hierarchical (flare), group comparisons
- [ ] **Story 4.4**: Add responsive design
  - Original was desktop-only (Windows 7/Server 2012)

## 📋 Epic 5: Infrastructure & Deployment
**Status**: 📋 BACKLOG

### Stories:
- [ ] **Story 5.1**: Create Docker setup
- [ ] **Story 5.2**: Set up CI/CD
  - GitHub Actions? GitLab CI?
- [ ] **Story 5.3**: Create deployment documentation

---

## Decision Log

### Epic 1 (COMPLETED):
- ✅ **Backend**: Python with FastAPI
- ✅ **Frontend**: React + D3 v7
- ✅ **Database**: PostgreSQL (+ TimescaleDB extension when needed)
- ✅ **Deployment**: Docker Compose (local dev + prod)

---
*Backlog created: 2026-12-20 | Updated: 2026-12-20*
