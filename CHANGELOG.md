# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Complete documentation system with 6-layer structure
- Architecture documentation (overview, three-loop-system)
- Module documentation (8 core modules)
- User guides (installation, configuration, operation-manual, troubleshooting)
- Optimization documentation (performance-report, optimization-guide, optimization-catalog)
- Development documentation (api-reference, extension-guide, testing-guide)
- Experiment reports (rl-experiments)
- Professional README with bilingual support

### Changed
- Restructured documentation from flat to hierarchical
- Standardized file naming conventions (lowercase with hyphens)
- Eliminated content duplication across documents
- Improved documentation navigation and cross-references

---

## [1.0.0] - 2026-04-10

### Added

#### Core Features
- Three-loop evolution mechanism (Inner/Middle/Outer Loop)
- Memory system (Context RAM, Vector DB, Knowledge Graph)
- Skill library with self-writing capability
- Simulation sandbox environment
- Reinforcement learning module
- LLM integration layer with caching

#### Inner Loop
- ReAct agent implementation
- Environment perception and dynamic planning
- Action execution and feedback collection
- Structured logging system

#### Middle Loop
- Error feature extraction and classification
- Similar error retrieval from vector database
- Multi-level attribution analysis
- Experience refinement and knowledge graph update
- Hypothesis generation

#### Outer Loop
- Sandbox environment setup
- Reinforcement learning training
- Skill generation with safety checks
- Skill evaluation and registration

#### Memory System
- Context RAM for short-term memory (<10ms access)
- JSON Vector DB for lightweight storage
- ChromaDB for production-grade vector storage
- Knowledge Graph for logical reasoning

#### Skill Library
- 5 primitive skills (grab, analyze, store, move, observe)
- Dynamic skill registration
- Self-writing capability with safety checks
- Multi-dimensional skill evaluation

#### Sandbox Environment
- 5 task types (sorting, navigation, assembly, data-processing, object-manipulation)
- Physics simulation engine
- Reward function design
- Environment pool for reuse

#### RL Module
- Multiple action strategies (greedy, ε-greedy, UCB, Thompson sampling)
- Hypothesis priority learning
- Training management
- Visualization tools

#### LLM Integration
- Support for OpenAI and Zhipu AI
- Two-level caching system (L1 memory + L2 Redis)
- Batch processing capability
- Environment pool for reuse

### Performance
- LLM response latency reduced by 60-80% (with cache)
- Environment initialization time reduced by 90-95% (with pool)
- Vector processing throughput increased by 200%
- Memory usage optimized by 40%

### Security
- AST static analysis for code safety
- Restricted execution environment
- Code length limits
- Execution timeout control

---

## [0.9.0] - 2026-03-15

### Added
- Basic three-loop architecture
- Simple memory management
- Basic skill execution
- Initial LLM integration

### Changed
- Improved error handling
- Optimized basic operations

---

## [0.8.0] - 2026-03-01

### Added
- Project initialization
- Basic project structure
- Core schema definitions
- Configuration management

---

## Version History

| Version | Date | Description |
|---------|------|-------------|
| 1.0.0 | 2026-04-10 | First stable release with complete documentation |
| 0.9.0 | 2026-03-15 | Beta release with core features |
| 0.8.0 | 2026-03-01 | Alpha release with basic structure |

---

## Release Notes

### Version 1.0.0

This is the first stable release of PROME (燧者) - an autonomous evolutionary agent architecture.

**Key Highlights**:

1. **Complete Three-Loop System**: Fully implemented Inner/Middle/Outer Loop with seamless integration
2. **Robust Memory System**: Three-layer memory architecture with fast access and intelligent retrieval
3. **Self-Evolving Skills**: Automatic skill generation, evaluation, and registration
4. **Production-Ready**: Optimized performance, comprehensive documentation, and extensive testing

**Breaking Changes**: None (first stable release)

**Migration Guide**: Not applicable (first stable release)

**Known Issues**:
- Neo4j integration requires manual setup
- Distributed caching not yet implemented
- Model quantization planned for future release

**Future Roadmap**:
- Distributed caching support
- Advanced RL algorithms
- Multi-task learning
- Transfer learning capabilities

---

For more details about each release, please see the [GitHub Releases](https://github.com/your-username/PROME/releases) page.
