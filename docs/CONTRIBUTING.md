# Contributing to OKReaper Script Repository

Thank you for your interest in contributing to this script repository! This document provides guidelines for contributing scripts, tools, and documentation.

## Getting Started

1. Fork the repository
2. Clone your fork locally
3. Create a new branch for your contribution
4. Make your changes
5. Test thoroughly
6. Submit a pull request

## Script Guidelines

### General Requirements

- **Documentation**: All scripts must include proper header documentation
- **Error Handling**: Implement appropriate error handling and validation
- **Cross-Platform**: Consider compatibility when possible
- **Security**: Follow security best practices
- **Testing**: Test scripts in safe environments before submission

### Header Documentation Template

#### Bash/Shell Scripts
```bash
#!/bin/bash
# Script Name: script_name.sh
# Description: Brief description of functionality
# Author: Your Name
# Version: 1.0
# Date: YYYY-MM-DD
# Dependencies: List required tools/packages
# Usage: ./script_name.sh [parameters]
# Examples:
#   ./script_name.sh --help
#   ./script_name.sh /path/to/file
```

#### Python Scripts
```python
#!/usr/bin/env python3
"""
Script Name: script_name.py
Description: Brief description of functionality
Author: Your Name
Version: 1.0
Date: YYYY-MM-DD
Dependencies: Python 3.x, required packages
Usage: python script_name.py [parameters]
"""
```

#### PowerShell Scripts
```powershell
# Script Name: script_name.ps1
# Description: Brief description of functionality
# Author: Your Name
# Version: 1.0
# Date: YYYY-MM-DD
# Dependencies: PowerShell version, required modules
# Usage: .\script_name.ps1 [parameters]
```

### Code Quality Standards

1. **Readability**: Use clear variable names and logical structure
2. **Comments**: Add comments for complex logic
3. **Error Messages**: Provide helpful error messages
4. **Exit Codes**: Use appropriate exit codes (0 for success, non-zero for errors)
5. **Input Validation**: Validate all user inputs
6. **Help Text**: Include usage instructions and help options

### Security Considerations

- Never hardcode passwords or sensitive information
- Validate and sanitize all inputs
- Use secure methods for file operations
- Implement proper permission checks
- Warn users about potentially destructive operations

## Directory Structure

Place your scripts in the appropriate directory:

- `scripts/bash/` - Shell scripts for Unix-like systems
- `scripts/python/` - Python scripts
- `scripts/powershell/` - PowerShell scripts for Windows
- `scripts/batch/` - Windows batch files
- `tools/` - Compiled tools or utilities
- `examples/` - Usage examples and templates
- `docs/` - Additional documentation

## Testing Requirements

Before submitting:

1. Test on the target platform(s)
2. Test with various input scenarios
3. Test error conditions
4. Verify cleanup operations work correctly
5. Check for resource leaks or hanging processes

## Pull Request Process

1. **Branch Naming**: Use descriptive branch names (e.g., `feature/network-scanner`, `fix/backup-script-bug`)
2. **Commit Messages**: Write clear, descriptive commit messages
3. **Description**: Provide a detailed description of changes
4. **Testing**: Include information about testing performed
5. **Documentation**: Update relevant documentation

### Pull Request Template

```markdown
## Description
Brief description of changes

## Type of Change
- [ ] New script/tool
- [ ] Bug fix
- [ ] Enhancement
- [ ] Documentation update

## Testing
- [ ] Tested on [platform/OS]
- [ ] Tested with various inputs
- [ ] Tested error conditions
- [ ] No breaking changes

## Checklist
- [ ] Code follows style guidelines
- [ ] Self-review completed
- [ ] Documentation updated
- [ ] Comments added for complex code
```

## Code Review Process

All submissions will be reviewed for:

- Functionality and correctness
- Security implications
- Code quality and style
- Documentation completeness
- Testing adequacy

## Questions or Issues?

If you have questions about contributing, please:

1. Check existing documentation
2. Search existing issues
3. Open a new issue with the "question" label
4. Contact the maintainers

Thank you for contributing to the OKReaper Script Repository!