"""SSH client wrapper for connecting to Raspberry Pis."""

import paramiko
import socket
from typing import Optional, Tuple
import os
from pathlib import Path


class SSHClient:
    """Wrapper around paramiko SSH client with connection pooling."""
    
    def __init__(
        self,
        host: str,
        username: str = "pi",
        key_path: Optional[str] = None,
        password: Optional[str] = None,
        port: int = 22,
        timeout: int = 30
    ):
        """
        Initialize SSH client.
        
        Args:
            host: Hostname or IP address
            username: SSH username (default: pi)
            key_path: Path to SSH private key (default: ~/.ssh/id_rsa)
            password: SSH password (if not using key)
            port: SSH port (default: 22)
            timeout: Connection timeout in seconds (default: 30)
        """
        self.host = host
        self.username = username
        self.port = port
        self.timeout = timeout
        self.password = password
        
        # Default to user's SSH key if not specified
        if key_path is None:
            key_path = str(Path.home() / ".ssh" / "id_rsa")
        self.key_path = key_path
        
        self.client: Optional[paramiko.SSHClient] = None
        self.connected = False
    
    def connect(self) -> bool:
        """
        Establish SSH connection.
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            self.client = paramiko.SSHClient()
            self.client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            
            # Try to load SSH key
            if os.path.exists(self.key_path):
                key = None
                key_types = [
                    paramiko.RSAKey,
                    paramiko.Ed25519Key,
                    paramiko.ECDSAKey,
                    paramiko.DSSKey
                ]
                
                # Try loading key with different types and passphrases
                for key_class in key_types:
                    try:
                        # First try without passphrase
                        key = key_class.from_private_key_file(self.key_path)
                        break
                    except paramiko.ssh_exception.PasswordRequiredException:
                        # Key is encrypted, try with password if available
                        if self.password:
                            try:
                                key = key_class.from_private_key_file(
                                    self.key_path,
                                    password=self.password
                                )
                                break
                            except Exception:
                                continue
                        else:
                            continue
                    except Exception:
                        continue
                
                # Try to connect with the loaded key
                if key:
                    try:
                        self.client.connect(
                            hostname=self.host,
                            port=self.port,
                            username=self.username,
                            pkey=key,
                            timeout=self.timeout,
                            allow_agent=False,
                            look_for_keys=False
                        )
                        self.connected = True
                        return True
                    except Exception as key_error:
                        # If key auth fails and we have a password, try password auth
                        if self.password:
                            pass  # Fall through to password auth
                        else:
                            raise key_error
            
            # Try password authentication if key auth failed or no key exists
            if self.password:
                self.client.connect(
                    hostname=self.host,
                    port=self.port,
                    username=self.username,
                    password=self.password,
                    timeout=self.timeout,
                    allow_agent=False,
                    look_for_keys=False
                )
                self.connected = True
                return True
            
            return False
            
        except (paramiko.SSHException, socket.timeout, socket.error) as e:
            self.connected = False
            raise ConnectionError(f"Failed to connect to {self.host}: {str(e)}")
    
    def execute_command(self, command: str) -> Tuple[str, str, int]:
        """
        Execute a command on the remote host.
        
        Args:
            command: Command to execute
            
        Returns:
            Tuple of (stdout, stderr, exit_code)
            
        Raises:
            RuntimeError: If not connected
            Exception: If command execution fails
        """
        if not self.connected or not self.client:
            raise RuntimeError("Not connected. Call connect() first.")
        
        try:
            stdin, stdout, stderr = self.client.exec_command(
                command,
                timeout=self.timeout
            )
            
            stdout_str = stdout.read().decode('utf-8')
            stderr_str = stderr.read().decode('utf-8')
            exit_code = stdout.channel.recv_exit_status()
            
            return stdout_str, stderr_str, exit_code
            
        except Exception as e:
            raise Exception(f"Failed to execute command '{command}': {str(e)}")
    
    def disconnect(self):
        """Close SSH connection."""
        if self.client:
            self.client.close()
            self.connected = False
    
    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.disconnect()
        return False
    
    def __del__(self):
        """Cleanup on deletion."""
        self.disconnect()


def verify_ssh_connection(host: str, username: str = "pi", timeout: int = 10) -> bool:
    """
    Verify if SSH connection is possible to a host.
    
    Args:
        host: Hostname or IP address
        username: SSH username
        timeout: Connection timeout in seconds
        
    Returns:
        True if connection successful, False otherwise
    """
    try:
        with SSHClient(host, username, timeout=timeout) as client:
            # Try a simple command to verify connection works
            stdout, stderr, code = client.execute_command("echo test")
            return code == 0 and "test" in stdout
    except Exception:
        return False
