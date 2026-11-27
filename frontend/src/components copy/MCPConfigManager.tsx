import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Label } from './ui/label';
import { Textarea } from './ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './ui/select';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './ui/tabs';
import { Alert, AlertDescription } from './ui/alert';
import { Badge } from './ui/badge';
import { Trash2, Download, Upload, Plus, Save, X } from 'lucide-react';
import { toast } from 'sonner';

interface MCPToolConfig {
  name: string;
  description: string;
  endpoint: string;
  method: string;
  headers?: Record<string, string>;
  parameters?: Record<string, any>;
  response_format?: string;
  timeout?: number;
  auth_type?: string;
  auth_config?: Record<string, string>;
  created_at?: string;
  updated_at?: string;
}

interface MCPConfigManagerProps {
  onToolAdded?: () => void;
}

export const MCPConfigManager: React.FC<MCPConfigManagerProps> = ({ onToolAdded }) => {
  const [tools, setTools] = useState<Record<string, MCPToolConfig>>({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
// Removed unused state variable 'editingTool'
  const [showAddForm, setShowAddForm] = useState(false);
  const [importJson, setImportJson] = useState('');
  const [newTool, setNewTool] = useState<Partial<MCPToolConfig>>({
    method: 'POST',
    response_format: 'json',
    timeout: 30,
    headers: {},
    parameters: {},
    auth_config: {}
  });

  useEffect(() => {
    loadTools();
  }, []);

  const loadTools = async () => {
    setLoading(true);
    try {
      const response = await fetch('/api/mcp/config/tools');
      const data = await response.json();
      
      if (data.success) {
        setTools(data.tools);
      } else {
        setError('Failed to load tools');
      }
    } catch (err) {
      setError('Failed to load tools');
      console.error('Error loading tools:', err);
    } finally {
      setLoading(false);
    }
  };

  const addTool = async () => {
    if (!newTool.name || !newTool.description || !newTool.endpoint) {
      toast.error('Please fill in all required fields');
      return;
    }

    try {
      const response = await fetch('/api/mcp/config/tools', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(newTool),
      });

      const data = await response.json();
      
      if (data.success) {
        toast.success('Tool added successfully');
        setNewTool({
          method: 'POST',
          response_format: 'json',
          timeout: 30,
          headers: {},
          parameters: {},
          auth_config: {}
        });
        setShowAddForm(false);
        loadTools();
        onToolAdded?.();
      } else {
        toast.error(data.error || 'Failed to add tool');
      }
    } catch (err) {
      toast.error('Failed to add tool');
      console.error('Error adding tool:', err);
    }
  };

  const removeTool = async (toolName: string) => {
    if (!confirm(`Are you sure you want to remove the tool "${toolName}"?`)) {
      return;
    }

    try {
      const response = await fetch(`/api/mcp/config/tools/${encodeURIComponent(toolName)}`, {
        method: 'DELETE',
      });

      const data = await response.json();
      
      if (data.success) {
        toast.success('Tool removed successfully');
        loadTools();
        onToolAdded?.();
      } else {
        toast.error(data.error || 'Failed to remove tool');
      }
    } catch (err) {
      toast.error('Failed to remove tool');
      console.error('Error removing tool:', err);
    }
  };

  const exportTool = async (toolName: string) => {
    try {
      const response = await fetch(`/api/mcp/config/tools/${encodeURIComponent(toolName)}/export`);
      const data = await response.json();
      
      if (data.success) {
        const blob = new Blob([JSON.stringify(data.config, null, 2)], {
          type: 'application/json',
        });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${toolName}-config.json`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
        toast.success('Tool configuration exported');
      } else {
        toast.error(data.error || 'Failed to export tool');
      }
    } catch (err) {
      toast.error('Failed to export tool');
      console.error('Error exporting tool:', err);
    }
  };

  const exportAllTools = async () => {
    try {
      const response = await fetch('/api/mcp/config/tools/export-all');
      const data = await response.json();
      
      if (data.success) {
        const blob = new Blob([JSON.stringify(data.config, null, 2)], {
          type: 'application/json',
        });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'all-mcp-tools-config.json';
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
        toast.success('All tool configurations exported');
      } else {
        toast.error(data.error || 'Failed to export tools');
      }
    } catch (err) {
      toast.error('Failed to export tools');
      console.error('Error exporting tools:', err);
    }
  };

  const importFromJson = async () => {
    if (!importJson.trim()) {
      toast.error('Please enter JSON configuration');
      return;
    }

    try {
      // Validate JSON first
      JSON.parse(importJson);
      
      const response = await fetch('/api/mcp/config/tools/import', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          config: importJson
        }),
      });

      const data = await response.json();
      
      if (data.success) {
        toast.success('Tool configuration imported successfully');
        setImportJson('');
        loadTools();
        onToolAdded?.();
      } else {
        toast.error(data.error || 'Failed to import configuration');
      }
    } catch (err) {
      if (err instanceof SyntaxError) {
        toast.error('Invalid JSON format');
      } else {
        toast.error('Failed to import configuration');
        console.error('Error importing configuration:', err);
      }
    }
  };

  const handleFileImport = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = (e) => {
        const content = e.target?.result as string;
        setImportJson(content);
      };
      reader.readAsText(file);
    }
  };

  if (loading) {
    return (
      <Card>
        <CardContent className="p-6">
          <div className="text-center">Loading MCP tools...</div>
        </CardContent>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center justify-between">
            Custom MCP Tools Configuration
            <div className="flex gap-2">
              <Button
                onClick={() => setShowAddForm(true)}
                
                className="h-8 px-3 text-xs flex items-center gap-1"
              >
                <Plus className="h-4 w-4" />
                Add Tool
              </Button>
              <Button
                onClick={exportAllTools}
                
                className="bg-secondary h-8 px-3 text-xs flex items-center gap-1"
                
              >
                <Download className="h-4 w-4" />
                Export All
              </Button>
            </div>
          </CardTitle>
        </CardHeader>
        <CardContent>
          {error && (
            <Alert className="mb-4">
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}

          <Tabs defaultValue="tools" className="w-full">
            <TabsList>
              <TabsTrigger value="tools">Manage Tools</TabsTrigger>
              <TabsTrigger value="import">Import JSON</TabsTrigger>
            </TabsList>

            <TabsContent className="space-y-4">
              {Object.keys(tools).length === 0 ? (
                <div className="text-center py-8 text-dark-500">
                  No custom MCP tools configured. Add one to get started.
                </div>
              ) : (
                <div className="space-y-4">
                  {Object.entries(tools).map(([name, tool]) => (
                    <Card key={name} className="border">
                      <CardContent className="p-4">
                        <div className="flex items-start justify-between">
                          <div className="flex-1">
                            <div className="flex items-center gap-2 mb-2">
                              <h3 className="font-semibold">{tool.name}</h3>
                              <Badge className="variant-outline">{tool.method}</Badge>
                              {tool.auth_type && (
                                <Badge className="bg-secondary">{tool.auth_type}</Badge>
                              )}
                            </div>
                            <p className="text-sm text-dark-600 mb-2">{tool.description}</p>
                            <p className="text-xs text-dark-500 font-mono">{tool.endpoint}</p>
                            {tool.created_at && (
                              <p className="text-xs text-dark-400 mt-1">
                                Created: {new Date(tool.created_at).toLocaleDateString()}
                              </p>
                            )}
                          </div>
                          <div className="flex gap-2">
                            <Button
                              onClick={() => exportTool(name)}
                              className="bg-transparent border hover:bg-dark-100 h-8 px-3 text-xs flex items-center gap-1"
                              
                            >
                              <Download className="h-3 w-3" />
                              Export
                            </Button>
                            <Button
                              onClick={() => removeTool(name)}
                              className="bg-red-500 hover:bg-red-600 text-white h-8 px-3 text-xs flex items-center gap-1"
                            >
                              <Trash2 className="h-3 w-3" />
                              Remove
                            </Button>
                          </div>
                        </div>
                      </CardContent>
                    </Card>
                  ))}
                </div>
              )}
            </TabsContent>

            <TabsContent className="space-y-4">
              <div className="space-y-4">
                <div>
                  <Label htmlFor="json-import">Import from JSON</Label>
                  <div className="flex gap-2 mt-2">
                    <Input
                      type="file"
                      accept=".json"
                      onChange={handleFileImport}
                      className="flex-1"
                    />
                    <Button
                      onClick={() => (document.querySelector('input[type="file"]') as HTMLInputElement)?.click()}
                      className="bg-transparent border hover:bg-dark-100 h-8 px-3 text-xs flex items-center gap-2"
                    >
                      <Upload className="h-4 w-4" />
                      Choose File
                    </Button>
                  </div>
                </div>
                
                <div>
                  <Label htmlFor="json-textarea">Or paste JSON configuration</Label>
                  <Textarea
                    id="json-textarea"
                    value={importJson}
                    onChange={(e: React.ChangeEvent<HTMLTextAreaElement>) => setImportJson(e.target.value)}
                    placeholder={`{
  "name": "my-custom-tool",
  "description": "Description of the tool",
  "endpoint": "https://api.example.com/endpoint",
  "method": "POST",
  "headers": {
    "Content-Type": "application/json"
  },
  "auth_type": "bearer",
  "auth_config": {
    "token": "your-api-token"
  }
}`}
                    className="min-h-[200px] font-mono text-sm"
                  />
                </div>
                
                <Button
                  onClick={importFromJson}
                  className="flex items-center gap-2"
                  disabled={!importJson.trim()}
                >
                  <Upload className="h-4 w-4" />
                  Import Configuration
                </Button>
              </div>
            </TabsContent>
          </Tabs>
        </CardContent>
      </Card>

      {/* Add Tool Form Modal */}
      {showAddForm && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center justify-between">
              Add New MCP Tool
              <Button
                onClick={() => setShowAddForm(false)}
                className="bg-transparent hover:bg-dark-100 h-8 px-2"
              >
                <X className="h-4 w-4" />
              </Button>
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label htmlFor="name">Tool Name *</Label>
                <Input
                  id="name"
                  value={newTool.name || ''}
                  onChange={(e: React.ChangeEvent<HTMLInputElement>) => setNewTool({ ...newTool, name: e.target.value })}
                  placeholder="my-custom-tool"
                />
              </div>
              <div>
                <Label htmlFor="method">HTTP Method</Label>
                <Select
                  value={newTool.method}
                  onValueChange={(value: string) => setNewTool({ ...newTool, method: value })}
                >
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="GET">GET</SelectItem>
                    <SelectItem value="POST">POST</SelectItem>
                    <SelectItem value="PUT">PUT</SelectItem>
                    <SelectItem value="DELETE">DELETE</SelectItem>
                    <SelectItem value="PATCH">PATCH</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>
            
            <div>
              <Label htmlFor="description">Description *</Label>
              <Input
                id="description"
                value={newTool.description || ''}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setNewTool({ ...newTool, description: e.target.value })}
                placeholder="Description of what this tool does"
              />
            </div>
            
            <div>
              <Label htmlFor="endpoint">Endpoint URL *</Label>
              <Input
                id="endpoint"
                value={newTool.endpoint || ''}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setNewTool({ ...newTool, endpoint: e.target.value })}
                placeholder="https://api.example.com/endpoint"
              />
            </div>
            
            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label htmlFor="timeout">Timeout (seconds)</Label>
                <Input
                  id="timeout"
                  type="number"
                  value={newTool.timeout || 30}
                  onChange={(e: React.ChangeEvent<HTMLInputElement>) => setNewTool({ ...newTool, timeout: parseInt(e.target.value) })}
                />
              </div>
              <div>
                <Label htmlFor="auth_type">Authentication Type</Label>
                <Select
                  value={newTool.auth_type || ''}
                  onValueChange={(value: string) => setNewTool({ ...newTool, auth_type: value || undefined })}
                >
                  <SelectTrigger>
                    <SelectValue>None</SelectValue>
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="none">None</SelectItem>
                    <SelectItem value="bearer">Bearer Token</SelectItem>
                    <SelectItem value="api_key">API Key</SelectItem>
                    <SelectItem value="basic">Basic Auth</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>
            
            <div className="flex gap-2">
              <Button onClick={addTool} className="flex items-center gap-2">
                <Save className="h-4 w-4" />
                Add Tool
              </Button>
              <Button
                onClick={() => setShowAddForm(false)}
                className="bg-transparent border hover:bg-dark-100"
              >
                Cancel
              </Button>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
};

export default MCPConfigManager;