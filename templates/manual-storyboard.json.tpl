{
  "project": "{{PROJECT_NAME}}",
  "abstract": "",
  "base_url": "http://127.0.0.1:3000",
  "start_command": "",
  "mock_routes": [
    {
      "url_pattern": "**/api/contact",
      "method": "POST",
      "status": 200,
      "body": { "success": true, "mocked": true }
    }
  ],
  "flows": [
    {
      "name": "Overview & Primary Flow",
      "viewport": "desktop",
      "steps": [
        {
          "action": "goto",
          "target": "/",
          "caption": "Open the primary workspace view",
          "highlight": "main",
          "featured_in_readme": "hero"
        }
      ]
    }
  ]
}
