# busctl Python Replacement - Installation Guide

## Overview

This solution provides a complete Python replacement for busctl with convenient Bash aliases. All the heavy lifting is done in Python, while Bash provides simple, memorable command shortcuts.

## Files

1. **busctl.py** - Main Python script (handles all busctl operations)
2. **busctl-aliases.sh** - Bash aliases that call the Python script

## Installation Steps

### 1. Install the Python Script

```bash
# Create bin directory if it doesn't exist
mkdir -p ~/bin

# Save busctl.py to ~/bin/
# Copy the Python script content and save as ~/bin/busctl.py

# Make it executable
chmod +x ~/bin/busctl.py

# Add ~/bin to PATH if not already there
echo 'export PATH="$HOME/bin:$PATH"' >> ~/.bashrc
```

### 2. Install Bash Aliases

```bash
# Save the bash aliases file
# Copy the bash script content and save as ~/busctl-aliases-env

# Add to .bashrc to load on every shell
echo 'source ~/busctl-aliases-env' >> ~/.bashrc

# Or source it now for current session
source ~/busctl-aliases-env
```

### 3. Verify Installation

```bash
# Check Python script is accessible
which busctl.py

# Test a command
bls

# Show help
bhelp
```

## Alternative Installation (Single Location)

If you prefer keeping both files in the same directory:

```bash
# Install to /usr/local/bin (requires sudo)
sudo cp busctl.py /usr/local/bin/
sudo chmod +x /usr/local/bin/busctl.py

# Update the bash aliases to point to correct location
export BUSCTL_PY="/usr/local/bin/busctl.py"

# Source the aliases
source busctl-aliases.sh
```

## Usage Examples

### Quick Start

```bash
# List all services
bls

# Explore a service
bexplore com.services.Examples.Counter

# Call a method
bcall com.services.Examples.Counter com.services.Examples.Counter Increment

# Get a property
bget com.services.Examples.Counter com.services.Examples.Counter Value

# Set a property
bset com.services.Examples.Counter com.services.Examples.Counter Value i 100

# Watch property changes
bwatch com.services.Examples.Counter com.services.Examples.Counter Value 1
```

### Advanced Examples

```bash
# Find all services matching pattern
bfind freedesktop

# List all methods
bmethods com.service.Examples.Counter

# Get all properties
bgetall com.service.Examples.Counter com.services.Examples.Counter

# Monitor bus activity
bmon org.freedesktop.DBus

# Batch operations
bbatch org.example.Interface GetStatus service1 service2 service3
```

## Configuration

### Enable Verbose Mode

```bash
# Temporarily
bverbose

# Permanently
echo 'export BUSCTL_VERBOSE=1' >> ~/.bashrc
```

### Custom Python Script Location

```bash
# If busctl.py is in a different location
export BUSCTL_PY="/path/to/busctl.py"
```

## Features

### All Commands Auto-Generate Paths
No need to manually specify object paths - they're generated from service names:
- `com.service.Examples.Counter` → `/com/service/Examples/Counter`

### Supports All busctl Flags
```bash
bcall --timeout=5 service interface method
bget --json=pretty service interface property
bi --xml-interface service
```

### User Bus Support
Every command has a `-u` or `u` suffix variant:
```bash
blsu        # List user bus services
biu         # Introspect user bus
bcallu      # Call method on user bus
bgetu       # Get property from user bus
```

### Interactive Features
```bash
bwatch      # Watch property changes in real-time
bmon        # Monitor bus messages
bexplore    # Interactive service explorer
```

## Troubleshooting

### Command not found: busctl.py

```bash
# Check if it's in PATH
which busctl.py

# If not, add ~/bin to PATH
export PATH="$HOME/bin:$PATH"
```

### Python script not found

Edit `~/busctl-aliases-env` and update the path:
```bash
BUSCTL_PY="/full/path/to/busctl.py"
```

### Aliases not working

```bash
# Re-source the aliases file
source ~/busctl-aliases-env

# Check if aliases are loaded
alias | grep ^b
```

## Comparison with Original Bash Version

| Feature | Bash Only | Python |
|---------|-----------|--------|
| Speed | Fast | Slightly slower (Python startup) |
| Maintenance | Complex bash parsing | Clean Python code |
| Error Handling | Basic | Robust |
| Extensibility | Difficult | Easy to extend |
| Parsing | Text manipulation | Proper parsing |
| Cross-platform | Bash required | Python 3 required |

## Uninstallation

```bash
# Remove Python script
rm ~/bin/busctl.py

# Remove aliases from .bashrc
# Edit ~/.bashrc and remove the source line

# Remove aliases file
rm ~/busctl-aliases-env
```

## Tips

1. **Tab Completion**: The aliases don't have tab completion by default. Consider using the full `busctl.py` command for complex operations.

2. **Verbose Mode**: Enable verbose mode when debugging to see actual busctl commands being executed.

3. **Custom Aliases**: Feel free to add your own aliases to `~/busctl-aliases-env` for frequently used operations.

4. **Scripting**: Use `busctl.py` directly in scripts for better error handling and output parsing.

## Additional Resources

- D-Bus Specification: https://dbus.freedesktop.org/doc/dbus-specification.html
- busctl man page: `man busctl`
- Python subprocess docs: https://docs.python.org/3/library/subprocess.html
