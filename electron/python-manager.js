const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');
const http = require('http');
const EventEmitter = require('events');

class PythonManager extends EventEmitter {
  constructor({ projectDir, port = 8420 }) {
    super();
    this.projectDir = projectDir;
    this.backendDir = path.join(projectDir, 'backend');
    this.venvDir = path.join(this.backendDir, '.venv');
    this.port = port;
    this.process = null;
    this.status = 'stopped';
    this.retryCount = 0;
    this.maxRetries = 3;
  }

  getStatus() {
    return {
      status: this.status,
      port: this.port,
      pid: this.process?.pid || null,
    };
  }

  async start() {
    this.status = 'starting';
    this.emit('statusChange', this.status);

    try {
      // Check if Python is available
      const pythonCmd = await this._findPython();
      if (!pythonCmd) {
        throw new Error('Python not found. Please install Python 3.10+');
      }
      console.log(`[PythonManager] Using Python: ${pythonCmd}`);

      // Ensure virtual environment exists
      await this._ensureVenv(pythonCmd);

      // Install/update requirements
      await this._installRequirements();

      // Start the backend server
      await this._startServer();

      // Wait for backend to be ready
      await this._waitForReady();

      this.status = 'ready';
      this.retryCount = 0;
      this.emit('ready');
      this.emit('statusChange', this.status);
    } catch (err) {
      this.status = 'error';
      this.emit('error', err.message);
      this.emit('statusChange', this.status);
      console.error('[PythonManager] Failed to start:', err.message);
    }
  }

  async stop() {
    if (this.process) {
      console.log('[PythonManager] Stopping Python backend...');
      this.process.kill('SIGTERM');
      this.process = null;
      this.status = 'stopped';
      this.emit('statusChange', this.status);
    }
  }

  async _findPython() {
    const candidates = process.platform === 'win32'
      ? ['python', 'python3', 'py']
      : ['python3', 'python'];

    for (const cmd of candidates) {
      try {
        const version = await this._exec(cmd, ['--version']);
        const match = version.match(/Python (\d+)\.(\d+)/);
        if (match && parseInt(match[1]) >= 3 && parseInt(match[2]) >= 10) {
          return cmd;
        }
      } catch {
        continue;
      }
    }
    return null;
  }

  async _ensureVenv(pythonCmd) {
    if (fs.existsSync(path.join(this.venvDir, 'Scripts', 'python.exe')) ||
        fs.existsSync(path.join(this.venvDir, 'bin', 'python'))) {
      console.log('[PythonManager] Virtual environment already exists');
      return;
    }

    console.log('[PythonManager] Creating virtual environment...');
    await this._exec(pythonCmd, ['-m', 'venv', `"${this.venvDir}"`]);
    console.log('[PythonManager] Virtual environment created');
  }

  async _installRequirements() {
    const requirementsFile = path.join(this.backendDir, 'requirements.txt');
    if (!fs.existsSync(requirementsFile)) {
      console.log('[PythonManager] No requirements.txt found, skipping install');
      return;
    }

    const pipCmd = this._getVenvPython().replace('python', 'pip').replace('python.exe', 'pip.exe');
    console.log('[PythonManager] Installing requirements...');
    
    // Use venv python -m pip for reliability
    const venvPython = this._getVenvPython();
    await this._exec(`"${venvPython}"`, ['-m', 'pip', 'install', '-r', `"${requirementsFile}"`, '--quiet'], {
      cwd: this.backendDir,
      timeout: 600000, // 10 minutes for first install
    });
    console.log('[PythonManager] Requirements installed');
  }

  _getVenvPython() {
    if (process.platform === 'win32') {
      return path.join(this.venvDir, 'Scripts', 'python.exe');
    }
    return path.join(this.venvDir, 'bin', 'python');
  }

  async _startServer() {
    const venvPython = this._getVenvPython();

    console.log(`[PythonManager] Starting uvicorn on port ${this.port}...`);

    this.process = spawn(`"${venvPython}"`, [
      '-m', 'uvicorn',
      'main:app',
      '--host', '127.0.0.1',
      '--port', String(this.port),
      '--log-level', 'info',
    ], {
      cwd: this.backendDir,
      stdio: ['pipe', 'pipe', 'pipe'],
      env: { ...process.env, PYTHONUNBUFFERED: '1' },
      shell: true,
    });

    this.process.stdout.on('data', (data) => {
      console.log(`[Backend] ${data.toString().trim()}`);
    });

    this.process.stderr.on('data', (data) => {
      console.log(`[Backend] ${data.toString().trim()}`);
    });

    this.process.on('exit', (code) => {
      console.log(`[PythonManager] Backend exited with code ${code}`);
      if (this.status === 'ready' && this.retryCount < this.maxRetries) {
        this.retryCount++;
        console.log(`[PythonManager] Restarting (attempt ${this.retryCount})...`);
        setTimeout(() => this.start(), 2000 * this.retryCount);
      }
    });
  }

  async _waitForReady(timeoutMs = 120000) {
    const start = Date.now();
    while (Date.now() - start < timeoutMs) {
      try {
        await this._httpGet(`http://127.0.0.1:${this.port}/api/health`);
        return;
      } catch {
        await new Promise((r) => setTimeout(r, 1000));
      }
    }
    throw new Error('Backend did not start within timeout');
  }

  _httpGet(url) {
    return new Promise((resolve, reject) => {
      http.get(url, (res) => {
        let data = '';
        res.on('data', (chunk) => data += chunk);
        res.on('end', () => {
          if (res.statusCode === 200) resolve(data);
          else reject(new Error(`HTTP ${res.statusCode}`));
        });
      }).on('error', reject);
    });
  }

  _exec(cmd, args, opts = {}) {
    return new Promise((resolve, reject) => {
      const proc = spawn(cmd, args, {
        ...opts,
        stdio: ['pipe', 'pipe', 'pipe'],
        shell: true,
      });
      let stdout = '';
      let stderr = '';
      proc.stdout.on('data', (d) => stdout += d.toString());
      proc.stderr.on('data', (d) => stderr += d.toString());
      proc.on('close', (code) => {
        if (code === 0) resolve(stdout.trim());
        else reject(new Error(stderr || `Exit code ${code}`));
      });
      if (opts.timeout) {
        setTimeout(() => {
          proc.kill();
          reject(new Error('Command timed out'));
        }, opts.timeout);
      }
    });
  }
}

module.exports = { PythonManager };
