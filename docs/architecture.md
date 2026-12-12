# ResolveAI – System Architecture

## 1. Project Overview
ResolveAI is an autonomous AI Product and Engineering Agent.
It understands business problems, gathers requirements, classifies requests, investigates bugs, and manages product requirements.

## 2. Technology Stack
- Frontend: React, Vite, Tailwind CSS
- Backend: FastAPI, Python
- LLM: Google Gemini
- Database: PostgreSQL
- Vector Search: pgvector
- ORM: SQLAlchemy
- Migration: Alembic
- Testing: Pytest
- Integration: GitHub API

## 3. Core Modules
1. Requirement Gathering
2. Intelligent Classification
3. Bug Investigation
4. PRD Generation
5. Ownership and Follow-ups
6. Knowledge Management

## 4. Architecture
React Frontend
  |
FastAPI Backend
  |
AI Orchestrator
  |
Specialized AI Modules
  |
Tools and Integrations
  |
PostgreSQL and pgvector

## 5. Security
- JWT Authentication
- Role-Based Access Control
- Environment-based Secrets
- Human Approval
- Audit Logging

## 6. Failure Handling
- API Retry
- Tool Failure Handling
- Test Validation
- Human Escalation
