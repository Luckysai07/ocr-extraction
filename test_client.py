import unittest
from unittest.mock import patch, MagicMock
from src.sarvam_client import SarvamClient

class TestSarvamClient(unittest.TestCase):
    def setUp(self):
        self.api_key = "test_key"

    @patch('src.sarvam_client.SarvamAI')
    @patch('src.sarvam_client.os.path.exists')
    def test_process_document(self, mock_exists, mock_sarvam_cls):
        # Setup mocks
        mock_exists.return_value = True
        
        # Mock the client instance
        mock_client_instance = MagicMock()
        mock_sarvam_cls.return_value = mock_client_instance
        
        # Mock the job object
        mock_job = MagicMock()
        mock_client_instance.document_intelligence.create_job.return_value = mock_job
        
        mock_job.start.return_value = "job_123"
        mock_job.wait_until_complete.return_value = {"status": "succeeded"}
        
        # Initialize client
        client = SarvamClient(self.api_key)
        
        # Mock file operations for download_output
        with patch('src.sarvam_client.tempfile.NamedTemporaryFile') as mock_temp:
            mock_temp.return_value.__enter__.return_value.name = "temp_mock.md"
            
            with patch('builtins.open', unittest.mock.mock_open(read_data="mock content")) as mock_file:
                 with patch('src.sarvam_client.os.remove'):
                    result = client.process_document("dummy_path.pdf")
        
        # Assertions
        self.assertEqual(result["job_id"], "job_123")
        self.assertEqual(result["content"], "mock content")
        self.assertEqual(result["format"], "md")
        
        # Verify method calls
        mock_client_instance.document_intelligence.create_job.assert_called_with(output_format="md")
        mock_job.upload_file.assert_called_with("dummy_path.pdf")
        mock_job.start.assert_called()
        mock_job.wait_until_complete.assert_called()
        mock_job.download_output.assert_called()

if __name__ == '__main__':
    unittest.main()
