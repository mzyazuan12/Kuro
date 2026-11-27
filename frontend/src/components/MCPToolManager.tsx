import React, { useState, useEffect } from 'react';
import { Plus, Settings, Trash2, Play, Eye, EyeOff, AlertCircle, CheckCircle } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import useMCPStore, { MCPTool } from '../store/mcp-store';

interface MCPToolManagerProps {
  isOpen: boolean;
  onClose: () => void;
}

const MCPToolManager: React.FC<MCPToolManagerProps> = ({ isOpen, onClose }) => {
  const {
    tools,
    isLoading,
    error,
    loadTools,
    addTool,
    removeTool,
    updateTool,
    executeTool,
    clearError
  } = useMCPStore();

  const [showAddForm, setShowAddForm] = useState(false);
  const [editingTool, setEditingTool] = useState<MCPTool | null>(null);
  const [testingTool, setTestingTool] = useState<string | null>(null);
  const [testParameters, setTestParameters] = useState<Record<string, any>>({});
  const [testResult, setTestResult] = useState<any>(null);

  useEffect(() => {
    if (isOpen) {
      loadTools();
    }
  }, [isOpen, loadTools]);

  const handleAddTool = async (toolData: Omit<MCPTool, 'id' | 'created_at' | 'updated_at'>) => {
    await addTool(toolData);
    setShowAddForm(false);
  };

  const handleUpdateTool = async (toolId: string, updates: Partial<MCPTool>) => {
    await updateTool(toolId, updates);
    setEditingTool(null);
  };

  const handleTestTool = async (toolId: string) => {
    setTestingTool(toolId);
    const result = await executeTool(toolId, testParameters);
    setTestResult(result);
    setTestingTool(null);
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <div className="fixed inset-0 bg-dark bg-opacity-50 flex items-center justify-center z-50 backdrop-blur-sm">
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.95 }}
            className="bg-white rounded-lg shadow-xl w-full max-w-4xl h-5/6 flex flex-col"
          >
            {/* Header */}
            <div className="flex items-center justify-between p-6 border-b">
              <h2 className="text-xl font-semibold text-dark-700">MCP Tool Manager</h2>
              <button
                onClick={onClose}
                className="text-dark-400 hover:text-dark-600 transition-colors"
              >
                ×
              </button>
            </div>

            {/* Error Display */}
            {error && (
              <div className="mx-6 mt-4 p-3 bg-red-50 border border-red-200 rounded-md flex items-center gap-2">
                <AlertCircle className="w-4 h-4 text-red-500" />
                <span className="text-red-700 text-sm">{error}</span>
                <button
                  onClick={clearError}
                  className="ml-auto text-red-500 hover:text-red-700"
                >
                  ×
                </button>
              </div>
            )}

            {/* Content */}
            <div className="flex-1 overflow-hidden flex">
              {/* Tools List */}
              <div className="w-1/2 border-r">
                <div className="p-4 border-b bg-dark-50">
                  <div className="flex items-center justify-between">
                    <h3 className="font-medium text-dark-700">Available Tools</h3>
                    <button
                      onClick={() => setShowAddForm(true)}
                      className="flex items-center gap-1 px-3 py-1 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors text-sm"
                    >
                      <Plus className="w-4 h-4" />
                      Add Tool
                    </button>
                  </div>
                </div>

                <div className="overflow-y-auto h-full p-4">
                  {isLoading ? (
                    <div className="text-center py-8 text-dark-500">Loading tools...</div>
                  ) : tools.length === 0 ? (
                    <div className="text-center py-8 text-dark-500">
                      No MCP tools configured yet.
                    </div>
                  ) : (
                    <div className="space-y-3">
                      {tools.map((tool) => (
                        <div
                          key={tool.id}
                          className="border rounded-lg p-3 hover:bg-dark-50 transition-colors"
                        >
                          <div className="flex items-start justify-between">
                            <div className="flex-1">
                              <div className="flex items-center gap-2">
                                <h4 className="font-medium text-dark-700">{tool.name}</h4>
                                <span className={`px-2 py-1 rounded-full text-xs ${'bg-green-100 text-green-800'}`}>
                                  Enabled
                                </span>
                              </div>
                              <p className="text-sm text-dark-600 mt-1">{tool.description}</p>
                              {tool.endpoint_url && (
                                <p className="text-xs text-dark-500 mt-1">{tool.endpoint_url}</p>
                              )}
                            </div>

                            <div className="flex items-center gap-1 ml-2">
                              <button
                                onClick={() => setTestingTool(tool.id)}
                                className="p-1 text-dark-400 hover:text-blue-600 transition-colors"
                                title="Test Tool"
                              >
                                <Play className="w-4 h-4" />
                              </button>
                              <button
                                onClick={() => setEditingTool(tool)}
                                className="p-1 text-dark-400 hover:text-blue-600 transition-colors"
                                title="Edit Tool"
                              >
                                <Settings className="w-4 h-4" />
                              </button>
                              <button
                                onClick={() => removeTool(tool.id)}
                                className="p-1 text-dark-400 hover:text-red-600 transition-colors"
                                title="Delete Tool"
                              >
                                <Trash2 className="w-4 h-4" />
                              </button>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              {/* Right Panel */}
              <div className="w-1/2 flex flex-col">
                <AnimatePresence mode="wait">
                  {showAddForm && (
                    <motion.div
                      key="add-form"
                      initial={{ opacity: 0, x: 20 }}
                      animate={{ opacity: 1, x: 0 }}
                      exit={{ opacity: 0, x: -20 }}
                      className="flex-1 flex flex-col"
                    >
                      <MCPToolForm
                        onSubmit={handleAddTool}
                        onCancel={() => setShowAddForm(false)}
                      />
                    </motion.div>
                  )}

                  {editingTool && (
                    <motion.div
                      key="edit-form"
                      initial={{ opacity: 0, x: 20 }}
                      animate={{ opacity: 1, x: 0 }}
                      exit={{ opacity: 0, x: -20 }}
                      className="flex-1 flex flex-col"
                    >
                      <MCPToolForm
                        tool={editingTool}
                        onSubmit={(data) => handleUpdateTool(editingTool.id, data as Partial<MCPTool>)}
                        onCancel={() => setEditingTool(null)}
                      />
                    </motion.div>
                  )}

                  {testingTool && (
                    <motion.div
                      key="tester"
                      initial={{ opacity: 0, x: 20 }}
                      animate={{ opacity: 1, x: 0 }}
                      exit={{ opacity: 0, x: -20 }}
                      className="flex-1 flex flex-col"
                    >
                      <MCPToolTester
                        tool={tools.find(t => t.id === testingTool)!}
                        onTest={handleTestTool}
                        onCancel={() => setTestingTool(null)}
                        result={testResult}
                        isLoading={isLoading}
                        setTestParameters={setTestParameters}
                      />
                    </motion.div>
                  )}

                  {!showAddForm && !editingTool && !testingTool && (
                    <motion.div
                      key="empty"
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      exit={{ opacity: 0 }}
                      className="flex-1 flex items-center justify-center text-dark-500"
                    >
                      Select a tool to edit or add a new one
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            </div>
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
};

// Tool Form Component
interface MCPToolFormProps {
  tool?: MCPTool;
  onSubmit: (data: Omit<MCPTool, 'id' | 'created_at' | 'updated_at'>) => void;
  onCancel: () => void;
}

const MCPToolForm: React.FC<MCPToolFormProps> = ({ tool, onSubmit, onCancel }) => {
  const [formData, setFormData] = useState({
    name: tool?.name || '',
    description: tool?.description || '',
    endpoint_url: tool?.endpoint_url || '',
    parameters: tool?.parameters ? JSON.stringify(tool.parameters, null, 2) : '',
    auth_type: tool?.auth_config?.type || 'none',
    auth_token: tool?.auth_config?.token || '',
    auth_key: tool?.auth_config?.key || '',
    auth_header: tool?.auth_config?.header || 'Authorization',
    enabled: tool?.enabled ?? true,
  });
  
  const [showAuthToken, setShowAuthToken] = useState(false);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    
    try {
      const parameters = formData.parameters ? JSON.parse(formData.parameters) : {};
      
      const toolData: Omit<MCPTool, 'id' | 'created_at' | 'updated_at'> = {
        name: formData.name,
        description: formData.description,
        endpoint_url: formData.endpoint_url,
        parameters,
        enabled: formData.enabled,
      };
      
      if (formData.auth_type !== 'none') {
        toolData.auth_config = {
          type: formData.auth_type as 'bearer' | 'api_key',
          header: formData.auth_header,
        };
        
        if (formData.auth_type === 'bearer') {
          toolData.auth_config.token = formData.auth_token;
        } else {
          toolData.auth_config.key = formData.auth_key;
        }
      }
      
      onSubmit(toolData);
    } catch (error) {
      alert('Invalid JSON in parameters field');
    }
  };

  return (
    <div className="flex-1 flex flex-col">
      <div className="p-4 border-b bg-dark-50">
        <h3 className="font-medium text-dark-700">
          {tool ? 'Edit Tool' : 'Add New Tool'}
        </h3>
      </div>
      
      <form onSubmit={handleSubmit} className="flex-1 overflow-y-auto p-4 space-y-4">
        <div>
          <label className="block text-sm font-medium text-dark-700 mb-1">
            Tool Name *
          </label>
          <input
            type="text"
            value={formData.name}
            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
      className="w-full px-3 py-2 border border-dark-300 rounded-md focus:outline-none focus:ring-0"
            required
          />
        </div>
        
        <div>
          <label className="block text-sm font-medium text-dark-700 mb-1">
            Description *
          </label>
          <textarea
            value={formData.description}
            onChange={(e) => setFormData({ ...formData, description: e.target.value })}
      className="w-full px-3 py-2 border border-dark-300 rounded-md focus:outline-none focus:ring-0"
            rows={2}
            required
          />
        </div>
        
        <div>
          <label className="block text-sm font-medium text-dark-700 mb-1">
            Endpoint URL
          </label>
          <input
            type="url"
            value={formData.endpoint_url}
            onChange={(e) => setFormData({ ...formData, endpoint_url: e.target.value })}
      className="w-full px-3 py-2 border border-dark-300 rounded-md focus:outline-none focus:ring-0"
            placeholder="https://api.example.com/tool"
          />
        </div>
        
        <div>
          <label className="block text-sm font-medium text-dark-700 mb-1">
            Parameters Schema (JSON) *
          </label>
          <textarea
            value={formData.parameters}
            onChange={(e) => setFormData({ ...formData, parameters: e.target.value })}
      className="w-full px-3 py-2 border border-dark-300 rounded-md focus:outline-none focus:ring-0 font-mono text-sm"
            rows={6}
            placeholder={`{
  "type": "object",
  "properties": {
    "query": {
      "type": "string",
      "description": "Search query"
    }
  },
  "required": ["query"]
}`}
            required
          />
        </div>
        
        <div>
          <label className="block text-sm font-medium text-dark-700 mb-1">
            Authentication
          </label>
          <select
            value={formData.auth_type}
            onChange={(e) => setFormData({ ...formData, auth_type: e.target.value })}
      className="w-full px-3 py-2 border border-dark-300 rounded-md focus:outline-none focus:ring-0"
          >
            <option value="none">No Authentication</option>
            <option value="bearer">Bearer Token</option>
            <option value="api_key">API Key</option>
          </select>
        </div>
        
        {formData.auth_type === 'bearer' && (
          <div>
            <label className="block text-sm font-medium text-dark-700 mb-1">
              Bearer Token
            </label>
            <div className="relative">
              <input
                type={showAuthToken ? 'text' : 'password'}
                value={formData.auth_token}
                onChange={(e) => setFormData({ ...formData, auth_token: e.target.value })}
      className="w-full px-3 py-2 pr-10 border border-dark-300 rounded-md focus:outline-none focus:ring-0"
              />
              <button
                type="button"
                onClick={() => setShowAuthToken(!showAuthToken)}
                className="absolute right-2 top-2 text-dark-400 hover:text-dark-600"
              >
                {showAuthToken ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
          </div>
        )}
        
        {formData.auth_type === 'api_key' && (
          <>
            <div>
              <label className="block text-sm font-medium text-dark-700 mb-1">
                API Key
              </label>
              <div className="relative">
                <input
                  type={showAuthToken ? 'text' : 'password'}
                  value={formData.auth_key}
                  onChange={(e) => setFormData({ ...formData, auth_key: e.target.value })}
      className="w-full px-3 py-2 pr-10 border border-dark-300 rounded-md focus:outline-none focus:ring-0"
                />
                <button
                  type="button"
                  onClick={() => setShowAuthToken(!showAuthToken)}
                  className="absolute right-2 top-2 text-dark-400 hover:text-dark-600"
                >
                  {showAuthToken ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>
            <div>
              <label className="block text-sm font-medium text-dark-700 mb-1">
                Header Name
              </label>
              <input
                type="text"
                value={formData.auth_header}
                onChange={(e) => setFormData({ ...formData, auth_header: e.target.value })}
      className="w-full px-3 py-2 border border-dark-300 rounded-md focus:outline-none focus:ring-0"
                placeholder="X-API-Key"
              />
            </div>
          </>
        )}
        
        <div className="flex items-center">
          <input
            type="checkbox"
            id="enabled"
            checked={formData.enabled}
            onChange={(e) => setFormData({ ...formData, enabled: e.target.checked })}
            className="mr-2"
          />
          <label htmlFor="enabled" className="text-sm text-dark-700">
            Enable this tool
          </label>
        </div>
        
        <div className="flex gap-2 pt-4">
          <button
            type="submit"
            className="flex-1 bg-blue-600 text-white py-2 px-4 rounded-md hover:bg-blue-700 transition-colors"
          >
            {tool ? 'Update Tool' : 'Add Tool'}
          </button>
          <button
            type="button"
            onClick={onCancel}
            className="flex-1 bg-dark-300 text-dark-700 py-2 px-4 rounded-md hover:bg-dark-400 transition-colors"
          >
            Cancel
          </button>
        </div>
      </form>
    </div>
  );
};

// Tool Tester Component
interface MCPToolTesterProps {
  tool: MCPTool;
  onTest: (toolId: string) => void;
  onCancel: () => void;
  result: any;
  isLoading: boolean;
  setTestParameters: (params: Record<string, any>) => void;
}

const MCPToolTester: React.FC<MCPToolTesterProps> = ({ 
  tool, 
  onTest, 
  onCancel, 
  result, 
  isLoading,
  setTestParameters
}) => {
  const [parameters, setParameters] = useState<Record<string, any>>({});
  
  const handleParameterChange = (key: string, value: any) => {
    setParameters(prev => ({ ...prev, [key]: value }));
  };
  
  const renderParameterInput = (key: string, schema: any) => {
    const value = parameters[key] || '';
    
    switch (schema.type) {
      case 'string':
        return (
          <input
            type="text"
            value={value}
            onChange={(e) => handleParameterChange(key, e.target.value)}
      className="w-full px-3 py-2 border border-dark-300 rounded-md focus:outline-none focus:ring-0"
            placeholder={schema.description}
          />
        );
      case 'number':
        return (
          <input
            type="number"
            value={value}
            onChange={(e) => handleParameterChange(key, parseFloat(e.target.value))}
      className="w-full px-3 py-2 border border-dark-300 rounded-md focus:outline-none focus:ring-0"
            placeholder={schema.description}
          />
        );
      case 'boolean':
        return (
          <select
            value={value.toString()}
            onChange={(e) => handleParameterChange(key, e.target.value === 'true')}
            className="w-full px-3 py-2 border border-dark-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="">Select...</option>
            <option value="true">True</option>
            <option value="false">False</option>
          </select>
        );
      default:
        return (
          <textarea
            value={typeof value === 'string' ? value : JSON.stringify(value, null, 2)}
            onChange={(e) => {
              try {
                const parsed = JSON.parse(e.target.value);
                handleParameterChange(key, parsed);
              } catch {
                handleParameterChange(key, e.target.value);
              }
            }}
      className="w-full px-3 py-2 border border-dark-300 rounded-md focus:outline-none focus:ring-0 font-mono text-sm"
            rows={3}
            placeholder={schema.description}
          />
        );
    }
  };

  return (
    <div className="flex-1 flex flex-col">
      <div className="p-4 border-b bg-dark-50">
        <h3 className="font-medium text-dark-700">Test Tool: {tool.name}</h3>
      </div>
      
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        <div>
          <h4 className="font-medium text-dark-700 mb-2">Parameters</h4>
          {tool.parameters?.properties && Object.keys(tool.parameters.properties).length > 0 ? (
            <div className="space-y-3">
              {Object.entries(tool.parameters.properties).map(([key, schema]: [string, any]) => (
                <div key={key}>
                  <label className="block text-sm font-medium text-dark-700 mb-1">
                    {key}
                    {tool.parameters?.required?.includes(key) && (
                      <span className="text-red-500 ml-1">*</span>
                    )}
                  </label>
                  {renderParameterInput(key, schema)}
                  {schema.description && (
                    <p className="text-xs text-dark-500 mt-1">{schema.description}</p>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <p className="text-dark-500 text-sm">No parameters required</p>
          )}
        </div>
        
        {result && (
          <div>
            <h4 className="font-medium text-dark-700 mb-2 flex items-center gap-2">
              Test Result
              {result.success ? (
                <CheckCircle className="w-4 h-4 text-green-500" />
              ) : (
                <AlertCircle className="w-4 h-4 text-red-500" />
              )}
            </h4>
            <div className="bg-dark-50 border rounded-md p-3">
              <pre className="text-sm overflow-auto">
                {JSON.stringify(result, null, 2)}
              </pre>
            </div>
          </div>
        )}
        
        <div className="flex gap-2 pt-4">
          <button
            onClick={() => onTest(tool.id)}
            disabled={isLoading}
            className="flex-1 bg-blue-600 text-white py-2 px-4 rounded-md hover:bg-blue-700 transition-colors disabled:opacity-50"
          >
            {isLoading ? 'Testing...' : 'Test Tool'}
          </button>
          <button
            onClick={onCancel}
            className="flex-1 bg-dark-300 text-dark-700 py-2 px-4 rounded-md hover:bg-dark-400 transition-colors"
          >
            Cancel
          </button>
        </div>
      </div>
    </div>
  );
};

export default MCPToolManager;