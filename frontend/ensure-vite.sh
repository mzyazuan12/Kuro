#!/bin/bash
# Script to ensure vite and dependencies are installed

cd "$(dirname "$0")"

# Install missing dependencies first (this might remove vite, so we Kiranstall after)
npm install react-refresh --save-dev --legacy-peer-deps --no-save 2>/dev/null || true

# Manually install @rolldown/pluginutils if npm fails (version required by plugin-react)
if [ ! -d "node_modules/@rolldown/pluginutils" ]; then
    echo "Installing @rolldown/pluginutils..."
    curl -L "https://registry.npmjs.org/@rolldown/pluginutils/-/pluginutils-1.0.0-beta.27.tgz" -o /tmp/pluginutils.tgz 2>/dev/null
    mkdir -p node_modules/@rolldown/pluginutils
    tar -xzf /tmp/pluginutils.tgz -C node_modules/@rolldown/pluginutils --strip-components=1 2>/dev/null
    rm -f /tmp/pluginutils.tgz
fi

# Install vite if missing (AFTER npm install to prevent removal)
if [ ! -d "node_modules/vite" ] || [ ! -f "node_modules/vite/bin/vite.js" ]; then
    echo "Installing vite..."
    curl -L https://registry.npmjs.org/vite/-/vite-5.4.21.tgz -o /tmp/vite-5.4.21.tgz 2>/dev/null
    mkdir -p node_modules/vite
    tar -xzf /tmp/vite-5.4.21.tgz -C node_modules/vite --strip-components=1 2>/dev/null
    rm -f /tmp/vite-5.4.21.tgz
    chmod +x node_modules/vite/bin/vite.js 2>/dev/null || true
fi

# Install @vitejs/plugin-react if missing
if [ ! -d "node_modules/@vitejs/plugin-react" ]; then
    echo "Installing @vitejs/plugin-react..."
    curl -L "https://registry.npmjs.org/@vitejs/plugin-react/-/plugin-react-4.7.0.tgz" -o /tmp/plugin-react.tgz 2>/dev/null
    mkdir -p node_modules/@vitejs/plugin-react
    tar -xzf /tmp/plugin-react.tgz -C node_modules/@vitejs/plugin-react --strip-components=1 2>/dev/null
    rm -f /tmp/plugin-react.tgz
fi

# Create symlink if missing
mkdir -p node_modules/.bin
if [ ! -L "node_modules/.bin/vite" ] && [ ! -f "node_modules/.bin/vite" ]; then
    echo "Creating vite symlink..."
    ln -sf ../vite/bin/vite.js node_modules/.bin/vite
fi

# Verify
if [ -f "node_modules/vite/bin/vite.js" ]; then
    echo "Vite setup complete!"
else
    echo "ERROR: Vite installation failed!"
    exit 1
fi
