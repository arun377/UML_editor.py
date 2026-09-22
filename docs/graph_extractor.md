

Extract/Process the graph information in below format for react flow presentation

const processes = [
  {
    id: 'process_1',
    name: 'Order Fulfillment',
    description: 'Handles order validation, payment, and shipment.',
    entryPoint: 'n1',
    exitPoint: 'n6',
    reference: 'BPMN_REF_001',
    confidence: 0.94,
    nodes: [
      { id: 'n1', type: 'startEvent', data: { label: 'Order Received', attributes: ['Source: Web', 'Trigger: API'] }, size: { width: 100, height: 100 }, position: { x: 50, y: 150 } },
      { id: 'n2', type: 'entity', data: { label: 'Validate Order', attributes: ['Checks inventory', 'Verifies address'] }, size: { width: 160, height: 64 }, position: { x: 250, y: 150 } },
      { id: 'n3', type: 'decision', data: { label: 'Payment Success?', attributes: ['Condition: status=200', 'Failure: Redirect to Retry'] }, size: { width: 128, height: 128 }, position: { x: 480, y: 150 } },
      { id: 'n4', type: 'entity', data: { label: 'Ship Item', attributes: ['Carrier: UPS', 'Status: Picked'] }, size: { width: 160, height: 64 }, position: { x: 720, y: 50 } },
      { id: 'n5', type: 'entity', data: { label: 'Cancel Order', attributes: ['Refund: Full', 'Email: Customer'] }, size: { width: 160, height: 64 }, position: { x: 720, y: 250 } },
      { id: 'n6', type: 'endEvent', data: { label: 'Process Complete', attributes: ['Log: Finished'] }, size: { width: 100, height: 100 }, position: { x: 970, y: 150 } }
    ],
    edges: [
      { id: 'e1-2', source: 'n1', target: 'n2', label: null },
      { id: 'e2-3', source: 'n2', target: 'n3', label: null },
      { id: 'e3-4', source: 'n3', target: 'n4', label: 'Yes' },
      { id: 'e3-5', source: 'n3', target: 'n5', label: 'No' },
      { id: 'e4-6', source: 'n4', target: 'n6', label: null },
      { id: 'e5-6', source: 'n5', target: 'n6', label: null },
    ],
  },
  {
    id: 'process_2',
    name: 'User Onboarding',
    description: 'Guides a new user through account creation and setup.',
    entryPoint: 'u1',
    exitPoint: 'u5',
    reference: 'BPMN_REF_002',
    confidence: 0.98,
    nodes: [
      { id: 'u1', type: 'startEvent', data: { label: 'User Signs Up', attributes: ['Input: Form', 'Validation: Basic'] }, size: { width: 100, height: 100 }, position: { x: 50, y: 200 } },
      { id: 'u2', type: 'entity', data: { label: 'Verify Email', attributes: ['Method: Token', 'TTL: 24h'] }, size: { width: 160, height: 64 }, position: { x: 250, y: 200 } },
      { id: 'u3', type: 'decision', data: { label: 'Verification Complete?', attributes: ['Timer: 1 hour', 'Timeout: Resend'] }, size: { width: 128, height: 128 }, position: { x: 450, y: 200 } },
      { id: 'u4', type: 'entity', data: { label: 'Create Profile', attributes: ['Setup: Defaults', 'Action: Send welcome'] }, size: { width: 160, height: 64 }, position: { x: 650, y: 200 } },
      { id: 'u5', type: 'endEvent', data: { label: 'Onboarding Done', attributes: ['Metric: Success'] }, size: { width: 100, height: 100 }, position: { x: 850, y: 200 } },
      { id: 'u6', type: 'entity', data: { label: 'Resend Email', attributes: ['Limit: 3 tries'] }, size: { width: 160, height: 64 }, position: { x: 450, y: 350 } },
    ],
    edges: [
      { id: 'ue1-2', source: 'u1', target: 'u2', label: null },
      { id: 'ue2-3', source: 'u2', target: 'u3', label: null },
      { id: 'ue3-4', source: 'u3', target: 'u4', label: 'Yes' },
      { id: 'ue4-5', source: 'u4', target: 'u5', label: null },
      { id: 'ue3-6', source: 'u3', target: 'u6', label: 'No' },
      { id: 'ue6-2', source: 'u6', target: 'u2', label: 'Retry' },
    ],
  },
];