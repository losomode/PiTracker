"""Tests for SSH client wrapper."""

import pytest
from unittest.mock import Mock, patch, MagicMock
import paramiko
from app.services.ssh_client import SSHClient, verify_ssh_connection


class TestSSHClient:
    """Test suite for SSHClient."""

    def test_init_defaults(self):
        """Test SSH client initialization with defaults."""
        client = SSHClient("192.168.1.100")
        
        assert client.host == "192.168.1.100"
        assert client.username == "pi"
        assert client.port == 22
        assert client.timeout == 30
        assert client.password is None
        assert not client.connected

    def test_init_custom_params(self):
        """Test SSH client initialization with custom parameters."""
        client = SSHClient(
            "192.168.1.100",
            username="admin",
            port=2222,
            password="secret",
            timeout=60
        )
        
        assert client.host == "192.168.1.100"
        assert client.username == "admin"
        assert client.port == 2222
        assert client.password == "secret"
        assert client.timeout == 60

    @patch('paramiko.SSHClient')
    @patch('os.path.exists')
    @patch('paramiko.RSAKey.from_private_key_file')
    def test_connect_with_key_success(self, mock_key, mock_exists, mock_ssh):
        """Test successful connection with SSH key."""
        mock_exists.return_value = True
        mock_key_instance = Mock()
        mock_key.return_value = mock_key_instance
        
        mock_client = Mock()
        mock_ssh.return_value = mock_client
        
        client = SSHClient("192.168.1.100")
        result = client.connect()
        
        assert result is True
        assert client.connected is True
        mock_client.set_missing_host_key_policy.assert_called_once()
        mock_client.connect.assert_called_once()

    @patch('paramiko.SSHClient')
    def test_connect_with_password_success(self, mock_ssh):
        """Test successful connection with password."""
        mock_client = Mock()
        mock_ssh.return_value = mock_client
        
        client = SSHClient("192.168.1.100", password="secret")
        result = client.connect()
        
        assert result is True
        assert client.connected is True
        mock_client.connect.assert_called()

    @patch('paramiko.SSHClient')
    @patch('os.path.exists')
    @patch('paramiko.RSAKey.from_private_key_file')
    def test_connect_with_encrypted_key(self, mock_key, mock_exists, mock_ssh):
        """Test connection with encrypted SSH key using password."""
        mock_exists.return_value = True
        
        # First call raises PasswordRequiredException
        mock_key.side_effect = [
            paramiko.ssh_exception.PasswordRequiredException("Key is encrypted"),
            Mock()  # Second call with password succeeds
        ]
        
        mock_client = Mock()
        mock_ssh.return_value = mock_client
        
        client = SSHClient("192.168.1.100", password="keypass")
        result = client.connect()
        
        assert result is True
        assert client.connected is True

    @patch('paramiko.SSHClient')
    def test_connect_timeout_error(self, mock_ssh):
        """Test connection timeout handling."""
        mock_client = Mock()
        mock_client.connect.side_effect = paramiko.SSHException("Connection timeout")
        mock_ssh.return_value = mock_client
        
        client = SSHClient("192.168.1.100", password="secret")
        
        with pytest.raises(ConnectionError) as exc_info:
            client.connect()
        
        assert "Failed to connect" in str(exc_info.value)
        assert client.connected is False

    @patch('paramiko.SSHClient')
    @patch('os.path.exists')
    def test_connect_no_key_no_password(self, mock_exists, mock_ssh):
        """Test connection fails when no key exists and no password provided."""
        mock_exists.return_value = False
        mock_client = Mock()
        mock_ssh.return_value = mock_client
        
        client = SSHClient("192.168.1.100")
        result = client.connect()
        
        assert result is False
        assert client.connected is False

    @patch('paramiko.SSHClient')
    def test_execute_command_success(self, mock_ssh):
        """Test successful command execution."""
        mock_client = Mock()
        mock_ssh.return_value = mock_client
        
        # Mock command execution
        mock_stdout = Mock()
        mock_stdout.read.return_value = b"output\n"
        mock_stdout.channel.recv_exit_status.return_value = 0
        
        mock_stderr = Mock()
        mock_stderr.read.return_value = b""
        
        mock_client.exec_command.return_value = (Mock(), mock_stdout, mock_stderr)
        
        client = SSHClient("192.168.1.100", password="secret")
        client.connect()
        
        stdout, stderr, code = client.execute_command("ls -la")
        
        assert stdout == "output\n"
        assert stderr == ""
        assert code == 0

    @patch('paramiko.SSHClient')
    def test_execute_command_not_connected(self, mock_ssh):
        """Test command execution fails when not connected."""
        client = SSHClient("192.168.1.100")
        
        with pytest.raises(RuntimeError) as exc_info:
            client.execute_command("ls")
        
        assert "Not connected" in str(exc_info.value)

    @patch('paramiko.SSHClient')
    def test_execute_command_with_error(self, mock_ssh):
        """Test command execution with non-zero exit code."""
        mock_client = Mock()
        mock_ssh.return_value = mock_client
        
        mock_stdout = Mock()
        mock_stdout.read.return_value = b""
        mock_stdout.channel.recv_exit_status.return_value = 1
        
        mock_stderr = Mock()
        mock_stderr.read.return_value = b"command not found\n"
        
        mock_client.exec_command.return_value = (Mock(), mock_stdout, mock_stderr)
        
        client = SSHClient("192.168.1.100", password="secret")
        client.connect()
        
        stdout, stderr, code = client.execute_command("invalid_command")
        
        assert stdout == ""
        assert "command not found" in stderr
        assert code == 1

    @patch('paramiko.SSHClient')
    def test_disconnect(self, mock_ssh):
        """Test SSH disconnection."""
        mock_client = Mock()
        mock_ssh.return_value = mock_client
        
        client = SSHClient("192.168.1.100", password="secret")
        client.connect()
        
        assert client.connected is True
        
        client.disconnect()
        
        assert client.connected is False
        mock_client.close.assert_called_once()

    @patch('paramiko.SSHClient')
    def test_context_manager(self, mock_ssh):
        """Test SSH client as context manager."""
        mock_client = Mock()
        mock_ssh.return_value = mock_client
        
        # Mock command execution
        mock_stdout = Mock()
        mock_stdout.read.return_value = b"test\n"
        mock_stdout.channel.recv_exit_status.return_value = 0
        
        mock_client.exec_command.return_value = (Mock(), mock_stdout, Mock())
        
        with SSHClient("192.168.1.100", password="secret") as client:
            assert client.connected is True
            stdout, stderr, code = client.execute_command("echo test")
            assert "test" in stdout
        
        # Should be disconnected after context exit
        mock_client.close.assert_called()

    @patch('paramiko.SSHClient')
    @patch('os.path.exists')
    def test_multiple_key_types_tried(self, mock_exists, mock_ssh):
        """Test that multiple key types are attempted."""
        mock_exists.return_value = True
        
        with patch('paramiko.RSAKey.from_private_key_file') as mock_rsa:
            with patch('paramiko.Ed25519Key.from_private_key_file') as mock_ed25519:
                # RSA fails, Ed25519 succeeds
                mock_rsa.side_effect = Exception("Not RSA")
                mock_ed25519.return_value = Mock()
                
                mock_client = Mock()
                mock_ssh.return_value = mock_client
                
                client = SSHClient("192.168.1.100")
                result = client.connect()
                
                assert result is True
                assert mock_rsa.called
                assert mock_ed25519.called

    @patch('paramiko.SSHClient')
    def test_command_execution_exception(self, mock_ssh):
        """Test command execution handles exceptions."""
        mock_client = Mock()
        mock_client.exec_command.side_effect = Exception("Execution failed")
        mock_ssh.return_value = mock_client
        
        client = SSHClient("192.168.1.100", password="secret")
        client.connect()
        
        with pytest.raises(Exception) as exc_info:
            client.execute_command("ls")
        
        assert "Failed to execute command" in str(exc_info.value)


class TestSSHConnectionHelper:
    """Test suite for verify_ssh_connection helper function."""

    @patch('app.services.ssh_client.SSHClient')
    def test_verify_ssh_connection_success(self, mock_ssh_class):
        """Test successful SSH connection verification."""
        mock_client = Mock()
        mock_client.execute_command.return_value = ("test\n", "", 0)
        mock_ssh_class.return_value.__enter__.return_value = mock_client
        mock_ssh_class.return_value.__exit__.return_value = False
        
        result = verify_ssh_connection("192.168.1.100")
        
        assert result is True

    @patch('app.services.ssh_client.SSHClient')
    def test_verify_ssh_connection_failure(self, mock_ssh_class):
        """Test failed SSH connection verification."""
        mock_ssh_class.return_value.__enter__.side_effect = Exception("Connection failed")
        
        result = verify_ssh_connection("192.168.1.100")
        
        assert result is False

    @patch('app.services.ssh_client.SSHClient')
    def test_verify_ssh_connection_bad_output(self, mock_ssh_class):
        """Test connection verification with unexpected command output."""
        mock_client = Mock()
        mock_client.execute_command.return_value = ("wrong\n", "", 0)
        mock_ssh_class.return_value.__enter__.return_value = mock_client
        mock_ssh_class.return_value.__exit__.return_value = False
        
        result = verify_ssh_connection("192.168.1.100")
        
        assert result is False

    @patch('app.services.ssh_client.SSHClient')
    def test_verify_ssh_connection_command_fails(self, mock_ssh_class):
        """Test connection verification when command returns non-zero exit code."""
        mock_client = Mock()
        mock_client.execute_command.return_value = ("test\n", "error", 1)
        mock_ssh_class.return_value.__enter__.return_value = mock_client
        mock_ssh_class.return_value.__exit__.return_value = False
        
        result = verify_ssh_connection("192.168.1.100")
        
        assert result is False


# Edge cases and fuzzing tests
class TestSSHClientEdgeCases:
    """Edge case tests for SSH client."""

    def test_empty_host(self):
        """Test initialization with empty host."""
        client = SSHClient("")
        assert client.host == ""

    def test_invalid_port(self):
        """Test initialization with invalid port."""
        client = SSHClient("192.168.1.100", port=-1)
        assert client.port == -1

    def test_very_long_host(self):
        """Test initialization with very long hostname."""
        long_host = "a" * 1000
        client = SSHClient(long_host)
        assert client.host == long_host

    @patch('paramiko.SSHClient')
    def test_disconnect_when_not_connected(self, mock_ssh):
        """Test disconnect when never connected."""
        client = SSHClient("192.168.1.100")
        client.disconnect()  # Should not raise
        
        assert client.connected is False

    @patch('paramiko.SSHClient')
    def test_disconnect_twice(self, mock_ssh):
        """Test calling disconnect multiple times."""
        mock_client = Mock()
        mock_ssh.return_value = mock_client
        
        client = SSHClient("192.168.1.100", password="secret")
        client.connect()
        
        client.disconnect()
        client.disconnect()  # Should not raise
        
        # close() should be called at least once
        assert mock_client.close.called

    def test_special_characters_in_username(self):
        """Test username with special characters."""
        client = SSHClient("192.168.1.100", username="user@domain.com")
        assert client.username == "user@domain.com"

    def test_special_characters_in_password(self):
        """Test password with special characters."""
        special_pass = "p@$$w0rd!#%"
        client = SSHClient("192.168.1.100", password=special_pass)
        assert client.password == special_pass
