/**
 * Ant Design 컴포넌트 전체 예제
 * 모든 주요 컴포넌트의 사용법을 담고 있습니다.
 */

import React, { useState } from "react";
import {
  // 기본 컴포넌트
  Button,
  Card,
  Input,
  Select,
  Typography,
  
  // 폼 컴포넌트
  Radio,
  Checkbox,
  Switch,
  DatePicker,
  TimePicker,
  Slider,
  Rate,
  Upload,
  Form,
  AutoComplete,
  InputNumber,
  Mentions,
  Cascader,
  TreeSelect,
  
  // 피드백 컴포넌트
  Modal,
  Drawer,
  Popover,
  Popconfirm,
  Tooltip,
  message,
  notification,
  Alert,
  Progress,
  Steps,
  Skeleton,
  Spin,
  Tag,
  Badge,
  
  // 데이터 표시
  Table,
  Avatar,
  Tabs,
  Pagination,
  Calendar,
  Timeline,
  Collapse,
  Tree,
  Transfer,
  Empty,
  Descriptions,
  Statistic,
  Result,
  
  // 네비게이션
  Menu,
  Dropdown,
  Breadcrumb,
  Anchor,
  Affix,
  
  // 레이아웃
  Space,
  Divider,
  Flex,
  Row,
  Col,
  Layout,
  
  // 기타
  Tour,
  FloatButton,
  Image,
  Carousel,
  QRCode,
  Segmented,
  ColorPicker,
} from "antd";

// 아이콘
import {
  UserOutlined,
  QuestionCircleOutlined,
  FileTextOutlined,
  MessageOutlined,
  UploadOutlined,
  SearchOutlined,
  HomeOutlined,
  SettingOutlined,
  InfoCircleOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined,
  WarningOutlined,
  PlusOutlined,
  MinusOutlined,
  EditOutlined,
  DeleteOutlined,
  DownloadOutlined,
  ReloadOutlined,
  HeartOutlined,
  StarOutlined,
  LikeOutlined,
  DislikeOutlined,
  ShareAltOutlined,
  CopyOutlined,
  EyeOutlined,
  EyeInvisibleOutlined,
  LockOutlined,
  UnlockOutlined,
  BellOutlined,
  MailOutlined,
  PhoneOutlined,
  GlobalOutlined,
  CloudUploadOutlined,
  PictureOutlined,
  VideoCameraOutlined,
  AudioOutlined,
  FileOutlined,
  FolderOutlined,
  FolderOpenOutlined,
  InboxOutlined,
  AppstoreOutlined,
  BarsOutlined,
  MenuOutlined,
  MoreOutlined,
  EllipsisOutlined,
  RightOutlined,
  LeftOutlined,
  UpOutlined,
  DownOutlined,
  ArrowUpOutlined,
  ArrowDownOutlined,
  ArrowLeftOutlined,
  ArrowRightOutlined,
  CaretUpOutlined,
  CaretDownOutlined,
  CaretLeftOutlined,
  CaretRightOutlined,
  DoubleRightOutlined,
  DoubleLeftOutlined,
  VerticalLeftOutlined,
  VerticalRightOutlined,
  VerticalAlignTopOutlined,
  VerticalAlignBottomOutlined,
  VerticalAlignMiddleOutlined,
  SwapOutlined,
  SwapLeftOutlined,
  SwapRightOutlined,
  EnterOutlined,
  RetweetOutlined,
  RollbackOutlined,
  RedoOutlined,
  UndoOutlined,
  ReloadOutlined as ReloadOutlinedIcon,
  CloseOutlined,
  CheckOutlined,
  CloseCircleFilled,
  CheckCircleFilled,
  InfoCircleFilled,
  ExclamationCircleFilled,
  WarningFilled,
  QuestionCircleFilled,
  StopOutlined,
  PauseOutlined,
  PlayCircleOutlined,
  FastForwardOutlined,
  FastBackwardOutlined,
  StepForwardOutlined,
  StepBackwardOutlined,
  ForwardOutlined,
  BackwardOutlined,
  ShrinkOutlined,
  ArrowsAltOutlined,
  FullscreenOutlined,
  FullscreenExitOutlined,
  CompressOutlined,
  ExpandOutlined,
  DragOutlined,
  OrderedListOutlined,
  UnorderedListOutlined,
  BorderOutlined,
  BorderInnerOutlined,
  BorderTopOutlined,
  BorderBottomOutlined,
  BorderLeftOutlined,
  BorderRightOutlined,
  BorderVerticleOutlined,
  BorderHorizontalOutlined,
  RadiusUpleftOutlined,
  RadiusUprightOutlined,
  RadiusBottomleftOutlined,
  RadiusBottomrightOutlined,
  RadiusSettingOutlined,
  ColumnWidthOutlined,
  ColumnHeightOutlined,
  ColumnHeightOutlined as ColumnHeightOutlinedIcon,
} from "@ant-design/icons";

const { Option } = Select;
const { TextArea } = Input;
const { Title, Paragraph, Text, Link } = Typography;
const { Header, Footer, Sider, Content } = Layout;

export default function AntDesignExamples() {
  const [modalOpen, setModalOpen] = useState(false);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [sliderValue, setSliderValue] = useState(23);
  const [rateValue, setRateValue] = useState(3);
  const [radioValue, setRadioValue] = useState("B");
  const [radioButtonValue, setRadioButtonValue] = useState("B");
  const [checkedList, setCheckedList] = useState(["B", "C", "E"]);
  const [autoCompleteValue, setAutoCompleteValue] = useState("");
  const [form] = Form.useForm();
  const [tourOpen, setTourOpen] = useState(false);

  // Message 예제
  const showMessage = () => {
    message.success("This is a success message");
  };

  const showMessageError = () => {
    message.error("This is an error message");
  };

  const showMessageWarning = () => {
    message.warning("This is a warning message");
  };

  const showMessageInfo = () => {
    message.info("This is an info message");
  };

  // Notification 예제
  const showNotification = () => {
    notification.success({
      title: "Notification Title",
      message: "This is the content of the notification.",
      placement: "topRight",
    });
  };

  // Modal 예제
  const showModal = () => {
    Modal.info({
      title: "Basic Modal",
      content: "You can use Modal to create a new floating layer over the current page to get user feedback.",
    });
  };

  // Modal.prompt 예제
  const showPrompt = () => {
    Modal.confirm({
      title: "Prompt Text",
      content: "This is a prompt modal",
      okText: "OK",
      cancelText: "Cancel",
    });
  };

  // Popconfirm 예제
  const handleConfirm = () => {
    console.log("Confirmed!");
  };

  // Steps 예제
  const stepsItems = [
    { title: "Finished", status: "finish" as const },
    { title: "In Progress", status: "process" as const, subTitle: "2" },
    { title: "Waiting", status: "wait" as const, subTitle: "3" },
  ];

  // Table 예제
  const tableColumns = [
    { title: "이름", dataIndex: "name", key: "name" },
    { title: "나이", dataIndex: "age", key: "age" },
    { title: "주소", dataIndex: "address", key: "address" },
  ];
  const tableData = [
    { key: "1", name: "홍길동", age: 32, address: "서울시" },
    { key: "2", name: "김철수", age: 28, address: "부산시" },
  ];

  // List 예제
  const listData = [
    "Create a services site 2015-09-01",
    "Create a services site 2015-09-01",
    "Create a services site 2015-09-01",
    "Create a services site 2015-09-01",
  ];

  // Tree 예제
  const treeData = [
    {
      title: "parent 1",
      key: "0-0",
      value: "0-0",
      children: [
        { title: "leaf", key: "0-0-0", value: "0-0-0" },
        { title: "leaf", key: "0-0-1", value: "0-0-1" },
      ],
    },
    {
      title: "parent 2",
      key: "0-1",
      value: "0-1",
      children: [{ title: "leaf", key: "0-1-0", value: "0-1-0" }],
    },
  ];

  // AutoComplete 옵션
  const autoCompleteOptions = [
    { value: "Burns Bay Road" },
    { value: "Downing Street" },
    { value: "Wall Street" },
  ];

  // Cascader 옵션
  const cascaderOptions = [
    {
      value: "zhejiang",
      label: "Zhejiang",
      children: [
        { value: "hangzhou", label: "Hangzhou" },
        { value: "ningbo", label: "Ningbo" },
      ],
    },
    {
      value: "jiangsu",
      label: "Jiangsu",
      children: [
        { value: "nanjing", label: "Nanjing" },
        { value: "suzhou", label: "Suzhou" },
      ],
    },
  ];

  // Transfer 데이터
  const [transferTargetKeys, setTransferTargetKeys] = useState<string[]>([]);
  const transferMockData = Array.from({ length: 20 }).map((_, i) => ({
    key: i.toString(),
    title: `content${i + 1}`,
    description: `description of content${i + 1}`,
  }));

  return (
    <div className="p-8 space-y-8 relative min-h-screen">
      <Title level={1}>Ant Design 컴포넌트 전체 예제</Title>

      {/* ========== Typography ========== */}
      <Card title="Typography (Title, Paragraph, Text, Link)" className="mb-6">
        <Space orientation="vertical">
          <div>
            <Title level={1}>Heading 1</Title>
            <Text type="secondary" className="ml-2">(Title)</Text>
          </div>
          <div>
            <Title level={2}>Heading 2</Title>
            <Text type="secondary" className="ml-2">(Title)</Text>
          </div>
          <div>
            <Title level={3}>Heading 3</Title>
            <Text type="secondary" className="ml-2">(Title)</Text>
          </div>
          <div>
            <Title level={4}>Heading 4</Title>
            <Text type="secondary" className="ml-2">(Title)</Text>
          </div>
          <div>
            <Title level={5}>Heading 5</Title>
            <Text type="secondary" className="ml-2">(Title)</Text>
          </div>
          <div>
            <Paragraph>
              Ant Design, a design language for background applications, is refined by Ant UED Team.
            </Paragraph>
            <Text type="secondary" className="ml-2">(Paragraph)</Text>
          </div>
          <div>
            <Text>Ant Design</Text>
            <Text type="secondary" className="ml-2">(Text)</Text>
          </div>
          <div>
            <Text type="secondary">secondary text</Text>
            <Text type="secondary" className="ml-2">(Text)</Text>
          </div>
          <div>
            <Text type="success">success text</Text>
            <Text type="secondary" className="ml-2">(Text)</Text>
          </div>
          <div>
            <Text type="warning">warning text</Text>
            <Text type="secondary" className="ml-2">(Text)</Text>
          </div>
          <div>
            <Text type="danger">danger text</Text>
            <Text type="secondary" className="ml-2">(Text)</Text>
          </div>
          <div>
            <Text disabled>disabled text</Text>
            <Text type="secondary" className="ml-2">(Text)</Text>
          </div>
          <div>
            <Text mark>mark text</Text>
            <Text type="secondary" className="ml-2">(Text)</Text>
          </div>
          <div>
            <Text code>code text</Text>
            <Text type="secondary" className="ml-2">(Text)</Text>
          </div>
          <div>
            <Text keyboard>keyboard text</Text>
            <Text type="secondary" className="ml-2">(Text)</Text>
          </div>
          <div>
            <Text underline>underline text</Text>
            <Text type="secondary" className="ml-2">(Text)</Text>
          </div>
          <div>
            <Text delete>delete text</Text>
            <Text type="secondary" className="ml-2">(Text)</Text>
          </div>
          <div>
            <Text strong>strong text</Text>
            <Text type="secondary" className="ml-2">(Text)</Text>
          </div>
          <div>
            <Link href="https://ant.design" target="_blank">
              Ant Design (Link)
            </Link>
            <Text type="secondary" className="ml-2">(Link)</Text>
          </div>
        </Space>
      </Card>

      {/* ========== Buttons ========== */}
      <Card title="Buttons (Button, Space.Compact)" className="mb-6">
        <Space wrap>
          <div>
            <Button type="primary">Primary Button</Button>
            <Text type="secondary" className="ml-2">(Button)</Text>
          </div>
          <div>
            <Button>Default Button</Button>
            <Text type="secondary" className="ml-2">(Button)</Text>
          </div>
          <div>
            <Button type="dashed">Dashed Button</Button>
            <Text type="secondary" className="ml-2">(Button)</Text>
          </div>
          <div>
            <Button type="text">Text Button</Button>
            <Text type="secondary" className="ml-2">(Button)</Text>
          </div>
          <div>
            <Button type="link">Link Button</Button>
            <Text type="secondary" className="ml-2">(Button)</Text>
          </div>
          <div>
            <Button danger>Danger Button</Button>
            <Text type="secondary" className="ml-2">(Button)</Text>
          </div>
          <div>
            <Button type="primary" danger>Primary Danger</Button>
            <Text type="secondary" className="ml-2">(Button)</Text>
          </div>
          <div>
            <Button type="primary" disabled>Disabled</Button>
            <Text type="secondary" className="ml-2">(Button)</Text>
          </div>
          <div>
            <Button type="primary" loading>Loading</Button>
            <Text type="secondary" className="ml-2">(Button)</Text>
          </div>
          <div>
            <Button type="primary" icon={<SearchOutlined />}>Search</Button>
            <Text type="secondary" className="ml-2">(Button)</Text>
          </div>
          <div>
            <Button type="primary" shape="round">Round Button</Button>
            <Text type="secondary" className="ml-2">(Button)</Text>
          </div>
          <div>
            <Button type="primary" shape="circle" icon={<SearchOutlined />} />
            <Text type="secondary" className="ml-2">(Button)</Text>
          </div>
          <div>
            <Space.Compact>
              <Button>Cancel</Button>
              <Button type="primary">OK</Button>
            </Space.Compact>
            <Text type="secondary" className="ml-2">(Space.Compact)</Text>
          </div>
        </Space>
      </Card>

      {/* ========== Inputs ========== */}
      <Card title="Inputs (Input, Input.Password, Input.Search, InputNumber, TextArea)" className="mb-6">
        <Space orientation="vertical" style={{ width: "100%" }} size="large">
          <div>
            <Input placeholder="Basic input" />
            <Text type="secondary" className="ml-2">(Input)</Text>
          </div>
          <div>
            <Input placeholder="Large input" size="large" />
            <Text type="secondary" className="ml-2">(Input)</Text>
          </div>
          <div>
            <Input placeholder="Small input" size="small" />
            <Text type="secondary" className="ml-2">(Input)</Text>
          </div>
          <div>
            <Input.Password placeholder="Password input" />
            <Text type="secondary" className="ml-2">(Input.Password)</Text>
          </div>
          <div>
            <Input.Search placeholder="Search input" enterButton="Search" />
            <Text type="secondary" className="ml-2">(Input.Search)</Text>
          </div>
          <div>
            <InputNumber min={1} max={10} defaultValue={3} />
            <Text type="secondary" className="ml-2">(InputNumber)</Text>
          </div>
          <div>
            <TextArea rows={4} placeholder="Textarea" />
            <Text type="secondary" className="ml-2">(TextArea)</Text>
          </div>
          <div>
            <Input
              prefix={<UserOutlined />}
              suffix={<SearchOutlined />}
              placeholder="Input with prefix and suffix"
            />
            <Text type="secondary" className="ml-2">(Input)</Text>
          </div>
          <div>
            <Input status="error" placeholder="Error status" />
            <Text type="secondary" className="ml-2">(Input)</Text>
          </div>
          <div>
            <Input status="warning" placeholder="Warning status" />
            <Text type="secondary" className="ml-2">(Input)</Text>
          </div>
        </Space>
      </Card>

      {/* ========== Form Components ========== */}
      <Card title="Form Components (DatePicker, TimePicker, Radio, Checkbox, Switch, Select, AutoComplete, Cascader, TreeSelect, Mentions, Slider, Rate, Upload)" className="mb-6">
        <Space orientation="vertical" style={{ width: "100%" }} size="large">
          {/* DatePicker */}
          <div>
            <Text className="mr-4">DatePicker:</Text>
            <DatePicker style={{ width: 200 }} />
            <Text type="secondary" className="ml-2">(DatePicker)</Text>
          </div>

          {/* TimePicker */}
          <div>
            <Text className="mr-4">TimePicker:</Text>
            <TimePicker style={{ width: 200 }} />
            <Text type="secondary" className="ml-2">(TimePicker)</Text>
          </div>

          {/* Radio */}
          <div>
            <Text className="mr-4">Radio (Default):</Text>
            <Radio.Group value={radioValue} onChange={(e) => setRadioValue(e.target.value)}>
              <Radio value="A">Option A</Radio>
              <Radio value="B">Option B</Radio>
              <Radio value="C">Option C</Radio>
              <Radio value="D" disabled>Option D</Radio>
              <Radio value="E" disabled>Option E</Radio>
            </Radio.Group>
            <Text type="secondary" className="ml-2">(Radio.Group, Radio)</Text>
          </div>

          {/* Radio Button Style */}
          <div>
            <Text className="mr-4">Radio (Button Style):</Text>
            <Radio.Group value={radioButtonValue} onChange={(e) => setRadioButtonValue(e.target.value)} optionType="button">
              <Radio.Button value="A">Option A</Radio.Button>
              <Radio.Button value="B">Option B</Radio.Button>
              <Radio.Button value="C">Option C</Radio.Button>
              <Radio.Button value="D" disabled>Option D</Radio.Button>
              <Radio.Button value="E" disabled>Option E</Radio.Button>
            </Radio.Group>
            <Text type="secondary" className="ml-2">(Radio.Group optionType="button")</Text>
          </div>

          {/* Checkbox */}
          <div>
            <Text className="mr-4">Checkbox:</Text>
            <Checkbox.Group
              value={checkedList}
              onChange={(list) => setCheckedList(list as string[])}
            >
              <Checkbox value="A">Option A</Checkbox>
              <Checkbox value="B">Option B</Checkbox>
              <Checkbox value="C">Option C</Checkbox>
              <Checkbox value="D">Option D</Checkbox>
              <Checkbox value="E">Option E</Checkbox>
            </Checkbox.Group>
            <Text type="secondary" className="ml-2">(Checkbox.Group, Checkbox)</Text>
          </div>

          {/* Switch */}
          <div>
            <Text className="mr-4">Switch:</Text>
            <Switch defaultChecked />
            <Switch className="ml-4" />
            <Switch defaultChecked className="ml-4" />
            <Switch disabled className="ml-4" />
            <Switch disabled defaultChecked className="ml-4" />
            <Text type="secondary" className="ml-2">(Switch)</Text>
          </div>

          {/* Select */}
          <div>
            <Text className="mr-4">Select:</Text>
            <Select defaultValue="option-a" style={{ width: 200 }}>
              <Option value="option-a">Option A</Option>
              <Option value="option-b">Option B</Option>
            </Select>
            <Text type="secondary" className="ml-2">(Select, Option)</Text>
          </div>

          {/* AutoComplete */}
          <div>
            <Text className="mr-4">AutoComplete:</Text>
            <AutoComplete
              style={{ width: 200 }}
              options={autoCompleteOptions}
              placeholder="Type to search"
              value={autoCompleteValue}
              onChange={setAutoCompleteValue}
            />
            <Text type="secondary" className="ml-2">(AutoComplete)</Text>
          </div>

          {/* Cascader */}
          <div>
            <Text className="mr-4">Cascader:</Text>
            <Cascader options={cascaderOptions} placeholder="Please select" style={{ width: 200 }} />
            <Text type="secondary" className="ml-2">(Cascader)</Text>
          </div>

          {/* TreeSelect */}
          <div>
            <Text className="mr-4">TreeSelect:</Text>
            <TreeSelect
              style={{ width: 200 }}
              treeData={treeData}
              placeholder="Please select"
            />
            <Text type="secondary" className="ml-2">(TreeSelect)</Text>
          </div>

          {/* Mentions */}
          <div>
            <Text className="mr-4">Mentions:</Text>
            <Mentions
              style={{ width: 200 }}
              rows={3}
              placeholder="Mention someone"
              options={[
                { value: "afc163", label: "afc163" },
                { value: "zombieJ", label: "zombieJ" },
                { value: "yesmeck", label: "yesmeck" },
              ]}
            />
            <Text type="secondary" className="ml-2">(Mentions)</Text>
          </div>

          {/* Slider */}
          <div>
            <Text className="mr-4">Slider:</Text>
            <div className="flex items-center gap-4">
              <Slider
                value={sliderValue}
                onChange={setSliderValue}
                min={0}
                max={100}
                style={{ width: 200, display: "inline-block" }}
              />
              <Text>Value: {sliderValue}</Text>
            </div>
            <div className="mt-4">
              <Slider
                defaultValue={50}
                min={0}
                max={100}
                style={{ width: 200, display: "inline-block" }}
              />
            </div>
            <Text type="secondary" className="ml-2">(Slider)</Text>
          </div>

          {/* Rate */}
          <div>
            <Text className="mr-4">Rate:</Text>
            <Rate value={rateValue} onChange={setRateValue} />
            <Text className="ml-4">Value: {rateValue}</Text>
            <Text type="secondary" className="ml-2">(Rate)</Text>
          </div>

          {/* Upload */}
          <div>
            <Text className="mr-4">Upload:</Text>
            <Upload>
              <Button icon={<UploadOutlined />}>Click to Upload</Button>
            </Upload>
            <Text type="secondary" className="ml-2">(Upload)</Text>
          </div>
        </Space>
      </Card>

      {/* ========== Form ========== */}
      <Card title="Form (Form, Form.Item)" className="mb-6">
        <Form
          form={form}
          layout="vertical"
          initialValues={{ remember: true }}
          onFinish={(values) => {
            console.log("Form values:", values);
            message.success("Form submitted!");
          }}
        >
          <Form.Item
            label="Username"
            name="username"
            rules={[{ required: true, message: "Please input your username!" }]}
          >
            <Input />
          </Form.Item>
          <Form.Item
            label="Password"
            name="password"
            rules={[{ required: true, message: "Please input your password!" }]}
          >
            <Input.Password />
          </Form.Item>
          <Form.Item name="remember" valuePropName="checked">
            <Checkbox>Remember me</Checkbox>
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit">
              Submit
            </Button>
          </Form.Item>
        </Form>
        <Text type="secondary" className="mt-2">(Form, Form.Item)</Text>
      </Card>

      {/* ========== Progress & Steps ========== */}
      <Card title="Progress & Steps (Steps, Progress)" className="mb-6">
        <Space orientation="vertical" style={{ width: "100%" }} size="large">
          {/* Steps */}
          <div>
            <Steps items={stepsItems} />
            <Text type="secondary" className="ml-2">(Steps)</Text>
          </div>

          {/* List with Step Indicators */}
          <div>
            <Title level={5}>List with Step Indicators</Title>
            <div className="space-y-4">
              {[1, 2, 3, 4].map((num) => (
                <div key={num} className="flex items-center justify-between p-4 border rounded">
                  <div>
                    <div className="font-medium">Ant Design Title {num}</div>
                    <div className="text-sm text-gray-500">
                      Ant Design, a design language for background applications
                    </div>
                  </div>
                  <Steps
                    size="small"
                    current={num - 1}
                    items={[
                      { title: "Step1" },
                      { title: "Step2" },
                      { title: "Step3" },
                    ]}
                  />
                </div>
              ))}
            </div>
            <Text type="secondary" className="ml-2">(List with Steps)</Text>
          </div>

          {/* Progress Bars */}
          <div>
            <Progress percent={50} />
            <Progress percent={100} status="success" />
            <Progress percent={30} status="exception" />
            <Progress percent={50} showInfo={false} />
            <Text type="secondary" className="ml-2">(Progress)</Text>
          </div>

          {/* Circular Progress */}
          <div className="flex gap-4 items-end">
            <div className="text-center">
              <Progress type="circle" percent={68} />
              <div className="mt-2 text-sm">In Progress</div>
            </div>
            <div className="text-center">
              <Progress type="circle" percent={100} status="success" />
              <div className="mt-2 text-sm">Success</div>
            </div>
            <div className="text-center">
              <Progress type="circle" percent={30} status="exception" />
              <div className="mt-2 text-sm">Failed</div>
            </div>
            <Progress type="circle" percent={75} format={(percent) => `${percent}%`} />
          </div>
          <Text type="secondary" className="ml-2">(Progress type="circle")</Text>
        </Space>
      </Card>

      {/* ========== Feedback Components ========== */}
      <Card title="Feedback Components (Modal, Drawer, Popover, Tooltip, Popconfirm, message, notification, Alert)" className="mb-6">
        <Space wrap>
          <div>
            <Button onClick={showModal}>Open Modal</Button>
            <Text type="secondary" className="ml-2">(Modal)</Text>
          </div>
          <div>
            <Button onClick={() => setDrawerOpen(true)}>Open Drawer</Button>
            <Text type="secondary" className="ml-2">(Drawer)</Text>
          </div>
          <div>
            <Popover
              content="The floating card popped by clicking."
              title="Popover Title"
              trigger="click"
            >
              <Button>Popover</Button>
            </Popover>
            <Text type="secondary" className="ml-2">(Popover)</Text>
          </div>
          <div>
            <Tooltip title="This is a tooltip">
              <Button>Tooltip</Button>
            </Tooltip>
            <Text type="secondary" className="ml-2">(Tooltip)</Text>
          </div>
          <div>
            <Popconfirm
              title="Are you sure?"
              onConfirm={handleConfirm}
              okText="OK"
              cancelText="Cancel"
            >
              <Button>Popconfirm</Button>
            </Popconfirm>
            <Text type="secondary" className="ml-2">(Popconfirm)</Text>
          </div>
          <div>
            <Button onClick={showMessage}>Show Message</Button>
            <Text type="secondary" className="ml-2">(message)</Text>
          </div>
          <div>
            <Button onClick={showMessageError}>Show Error</Button>
            <Text type="secondary" className="ml-2">(message.error)</Text>
          </div>
          <div>
            <Button onClick={showMessageWarning}>Show Warning</Button>
            <Text type="secondary" className="ml-2">(message.warning)</Text>
          </div>
          <div>
            <Button onClick={showMessageInfo}>Show Info</Button>
            <Text type="secondary" className="ml-2">(message.info)</Text>
          </div>
          <div>
            <Button onClick={showNotification}>Show Notification</Button>
            <Text type="secondary" className="ml-2">(notification)</Text>
          </div>
          <div>
            <Button onClick={showPrompt}>Prompt Text</Button>
            <Text type="secondary" className="ml-2">(Modal.prompt)</Text>
          </div>
        </Space>

        <Divider />

        <Space orientation="vertical" style={{ width: "100%" }}>
          <div>
            <div className="mb-2">
              <div className="bg-green-50 border border-green-200 rounded p-3 flex items-center gap-2">
                <CheckCircleOutlined className="text-green-500" />
                <span className="text-green-700">This is a normal message</span>
              </div>
            </div>
            <div className="mb-2">
              <div className="bg-green-50 border border-green-200 rounded p-3 flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <CheckCircleOutlined className="text-green-500" />
                  <span className="text-green-700">Success Text</span>
                </div>
                <CloseOutlined className="text-gray-400 cursor-pointer" />
              </div>
            </div>
            <Text type="secondary" className="ml-2">(Message Bars)</Text>
          </div>
          <div>
            <Alert title="Success Text" type="success" />
            <Text type="secondary" className="ml-2">(Alert)</Text>
          </div>
          <div>
            <Alert title="Info Text" type="info" />
            <Text type="secondary" className="ml-2">(Alert)</Text>
          </div>
          <div>
            <Alert title="Warning Text" type="warning" />
            <Text type="secondary" className="ml-2">(Alert)</Text>
          </div>
          <div>
            <Alert title="Error Text" type="error" />
            <Text type="secondary" className="ml-2">(Alert)</Text>
          </div>
          <div>
            <Alert
              title="Alert with description"
              description="This is a detailed description."
              type="info"
              showIcon
              closable
            />
            <Text type="secondary" className="ml-2">(Alert)</Text>
          </div>
        </Space>
      </Card>

      {/* ========== Loading ========== */}
      <Card title="Loading (Spin, Skeleton)" className="mb-6">
        <Space size="large">
          <div>
            <Spin size="small" />
            <Text type="secondary" className="ml-2">(Spin)</Text>
          </div>
          <div>
            <Spin />
            <Text type="secondary" className="ml-2">(Spin)</Text>
          </div>
          <div>
            <Spin size="large" />
            <Text type="secondary" className="ml-2">(Spin)</Text>
          </div>
          <div>
            <Spin tip="Loading...">
              <div style={{ padding: "50px", background: "rgba(0,0,0,0.05)", borderRadius: "4px" }}>
                Content
              </div>
            </Spin>
            <Text type="secondary" className="ml-2">(Spin)</Text>
          </div>
        </Space>

        <Divider />

        <div>
          <Skeleton active />
          <Text type="secondary" className="ml-2">(Skeleton)</Text>
        </div>
        <div>
          <Skeleton active avatar paragraph={{ rows: 4 }} />
          <Text type="secondary" className="ml-2">(Skeleton)</Text>
        </div>
      </Card>

      {/* ========== Tags & Badges ========== */}
      <Card title="Tags & Badges (Tag, Badge)" className="mb-6">
        <Space wrap>
          <div>
            <Tag>Tag</Tag>
            <Text type="secondary" className="ml-2">(Tag)</Text>
          </div>
          <div>
            <Tag color="green">Green</Tag>
            <Text type="secondary" className="ml-2">(Tag)</Text>
          </div>
          <div>
            <Tag color="blue">Blue</Tag>
            <Text type="secondary" className="ml-2">(Tag)</Text>
          </div>
          <div>
            <Tag color="gold">Gold</Tag>
            <Text type="secondary" className="ml-2">(Tag)</Text>
          </div>
          <div>
            <Tag color="red">Red</Tag>
            <Text type="secondary" className="ml-2">(Tag)</Text>
          </div>
          <div>
            <Tag color="purple">Purple</Tag>
            <Text type="secondary" className="ml-2">(Tag)</Text>
          </div>
          <div>
            <Tag color="cyan">Cyan</Tag>
            <Text type="secondary" className="ml-2">(Tag)</Text>
          </div>
          <div>
            <Tag color="success" closable>
              Success Text
            </Tag>
            <Text type="secondary" className="ml-2">(Tag)</Text>
          </div>
          <div>
            <Badge count={5}>
              <span className="p-2 bg-gray-200 rounded">Status</span>
            </Badge>
            <Text type="secondary" className="ml-2">(Badge)</Text>
          </div>
          <div>
            <Badge count={0} showZero>
              <span className="p-2 bg-gray-200 rounded">Zero</span>
            </Badge>
            <Text type="secondary" className="ml-2">(Badge)</Text>
          </div>
          <div>
            <Badge dot>
              <span className="p-2 bg-gray-200 rounded">Dot</span>
            </Badge>
            <Text type="secondary" className="ml-2">(Badge)</Text>
          </div>
          <div>
            <Badge count={99} overflowCount={10}>
              <span className="p-2 bg-gray-200 rounded">Overflow</span>
            </Badge>
            <Text type="secondary" className="ml-2">(Badge)</Text>
          </div>
        </Space>
      </Card>

      {/* ========== Data Display ========== */}
      <Card title="Data Display (Table, Avatar, Empty, Descriptions, Statistic, Result)" className="mb-6">
        <Space orientation="vertical" style={{ width: "100%" }} size="large">
          {/* Table */}
          <div>
            <Title level={5}>Table</Title>
            <Table columns={tableColumns} dataSource={tableData} pagination={false} />
            <Text type="secondary" className="ml-2">(Table)</Text>
          </div>

          {/* List (Deprecated - 대체 예제) */}
          <div>
            <Title level={5}>List (Deprecated - Table로 대체 권장)</Title>
            <div className="space-y-2">
              {listData.map((item, index) => (
                <div key={index} className="flex items-center gap-3 p-3 border rounded">
                  <Avatar icon={<UserOutlined />} />
                  <div>
                    <div className="font-medium">{item}</div>
                    <div className="text-sm text-gray-500">
                      Ant Design, a design language for background applications
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Timeline List */}
          <div>
            <Title level={5}>Timeline List</Title>
            <div className="space-y-2">
              {listData.map((item, index) => (
                <div key={index} className="flex items-start gap-3">
                  <div className="w-2 h-2 rounded-full bg-blue-500 mt-2" />
                  <div className="text-sm">{item}</div>
                </div>
              ))}
            </div>
            <Text type="secondary" className="ml-2">(Timeline List)</Text>
          </div>

          {/* Avatar */}
          <div>
            <Title level={5}>Avatar</Title>
            <Space>
              <Avatar icon={<UserOutlined />} />
              <Avatar>U</Avatar>
              <Avatar src="https://api.dicebear.com/7.x/avataaars/svg?seed=Avatar" />
              <Avatar style={{ backgroundColor: "#87d068" }} icon={<UserOutlined />} />
              <Avatar size="large" icon={<UserOutlined />} />
              <Avatar size="small" icon={<UserOutlined />} />
            </Space>
            <Text type="secondary" className="ml-2">(Avatar)</Text>
          </div>

          {/* Avatar Groups */}
          <div>
            <Title level={5}>Avatar Groups</Title>
            <Space>
              <Avatar.Group>
                <Avatar icon={<UserOutlined />} />
                <Avatar>U</Avatar>
                <Avatar src="https://api.dicebear.com/7.x/avataaars/svg?seed=Avatar" />
              </Avatar.Group>
              <Avatar.Group>
                <Avatar icon={<UserOutlined />} />
                <Avatar>U</Avatar>
                <Avatar src="https://api.dicebear.com/7.x/avataaars/svg?seed=Avatar2" />
              </Avatar.Group>
            </Space>
            <Text type="secondary" className="ml-2">(Avatar.Group)</Text>
          </div>

          {/* Empty */}
          <div>
            <Title level={5}>Empty</Title>
            <Empty description="No Data" />
            <Text type="secondary" className="ml-2">(Empty)</Text>
          </div>

          {/* Descriptions */}
          <div>
            <Title level={5}>Descriptions</Title>
            <Descriptions title="User Info" bordered>
              <Descriptions.Item label="UserName">Zhou Maomao</Descriptions.Item>
              <Descriptions.Item label="Telephone">1810000000</Descriptions.Item>
              <Descriptions.Item label="Live">Hangzhou, Zhejiang</Descriptions.Item>
              <Descriptions.Item label="Remark">empty</Descriptions.Item>
              <Descriptions.Item label="Address">
                No. 18, Wantang Road, Xihu District, Hangzhou, Zhejiang, China
              </Descriptions.Item>
            </Descriptions>
            <Text type="secondary" className="ml-2">(Descriptions, Descriptions.Item)</Text>
          </div>

          {/* Statistic */}
          <div>
            <Title level={5}>Statistic</Title>
            <Row gutter={16}>
              <Col span={12}>
                <Statistic title="Active Users" value={1128} prefix={<UserOutlined />} />
              </Col>
              <Col span={12}>
                <Statistic
                  title="Account Balance (CNY)"
                  value={112893}
                  precision={2}
                  prefix="¥"
                />
              </Col>
            </Row>
            <Text type="secondary" className="ml-2">(Statistic)</Text>
          </div>

          {/* Result */}
          <div>
            <Title level={5}>Result</Title>
            <Result
              status="success"
              title="Successfully Purchased Cloud Server ECS!"
              subTitle="Order number: 2017182818828182881 Cloud server configuration takes 1-5 minutes, please wait."
              extra={[
                <Button type="primary" key="console">
                  Go Console
                </Button>,
                <Button key="buy">Buy Again</Button>,
              ]}
            />
            <Text type="secondary" className="ml-2">(Result)</Text>
          </div>
        </Space>
      </Card>

      {/* ========== Navigation ========== */}
      <Card title="Navigation (Tabs, Pagination, Breadcrumb, Menu, Dropdown, Anchor)" className="mb-6">
        <Space orientation="vertical" style={{ width: "100%" }} size="large">
          {/* Tabs */}
          <div>
            <Title level={5}>Tabs</Title>
            <Tabs
              defaultActiveKey="1"
              items={[
                { key: "1", label: "Tab1", children: "Content of Tab 1" },
                { key: "2", label: "Tab2", children: "Content of Tab 2" },
                { key: "3", label: "Tab3", children: "Content of Tab 3" },
              ]}
            />
            <Text type="secondary" className="ml-2">(Tabs)</Text>
          </div>

          {/* Tabs with Dropdown */}
          <div>
            <Title level={5}>Tabs with Dropdown</Title>
            <div className="flex items-center gap-2">
              <Tabs
                defaultActiveKey="1"
                items={[
                  { key: "1", label: "Tab1", children: "Content of Tab 1" },
                  { key: "2", label: "Tab2", children: "Content of Tab 2" },
                  { key: "3", label: "Tab3", children: "Content of Tab 3" },
                ]}
              />
              <Dropdown
                menu={{
                  items: [
                    { key: "1", label: "More Tab 1" },
                    { key: "2", label: "More Tab 2" },
                  ],
                }}
              >
                <Button>
                  Dropdown <DownOutlined />
                </Button>
              </Dropdown>
            </div>
            <Text type="secondary" className="ml-2">(Tabs with Dropdown)</Text>
          </div>

          {/* Pagination */}
          <div>
            <Title level={5}>Pagination</Title>
            <Pagination defaultCurrent={2} total={90} pageSize={10} />
            <Pagination className="mt-4" defaultCurrent={1} total={5} simple />
            <Text type="secondary" className="ml-2">(Pagination)</Text>
          </div>

          {/* Breadcrumb */}
          <div>
            <Title level={5}>Breadcrumb</Title>
            <Breadcrumb
              items={[
                { title: "Home" },
                { title: "Application Center", href: "" },
                { title: "Application List", href: "" },
                { title: "An Application" },
              ]}
            />
            <Text type="secondary" className="ml-2">(Breadcrumb)</Text>
          </div>

          {/* Menu */}
          <div>
            <Title level={5}>Menu</Title>
            <Menu
              mode="horizontal"
              defaultSelectedKeys={["1"]}
              items={[
                {
                  key: "1",
                  icon: <HomeOutlined />,
                  label: "Navigation One",
                },
                {
                  key: "2",
                  icon: <SettingOutlined />,
                  label: "Navigation Two",
                },
                {
                  key: "sub1",
                  icon: <InfoCircleOutlined />,
                  label: "Navigation Three",
                  children: [
                    { key: "3", label: "Option 1" },
                    { key: "4", label: "Option 2" },
                  ],
                },
              ]}
            />
            <Text type="secondary" className="ml-2">(Menu)</Text>
          </div>

          {/* Dropdown */}
          <div>
            <Title level={5}>Dropdown</Title>
            <Dropdown
              menu={{
                items: [
                  { key: "1", label: "Menu Item 1", icon: <UserOutlined /> },
                  { key: "2", label: "Menu Item 2", icon: <SettingOutlined /> },
                  { type: "divider" },
                  { key: "3", label: "Menu Item 3", danger: true },
                ],
              }}
            >
              <Button>
                Dropdown <DownOutlined />
              </Button>
            </Dropdown>
            <Text type="secondary" className="ml-2">(Dropdown)</Text>
          </div>

          {/* Anchor */}
          <div>
            <Title level={5}>Anchor</Title>
            <Anchor
              items={[
                { key: "part-1", href: "#part-1", title: "Part 1" },
                { key: "part-2", href: "#part-2", title: "Part 2" },
                { key: "part-3", href: "#part-3", title: "Part 3" },
              ]}
            />
            <Text type="secondary" className="ml-2">(Anchor)</Text>
          </div>
        </Space>
      </Card>

      {/* ========== Calendar ========== */}
      <Card title="Calendar (Calendar)" className="mb-6">
        <Calendar fullscreen={false} />
        <Text type="secondary" className="ml-2">(Calendar)</Text>
      </Card>

      {/* ========== Tour ========== */}
      <Card title="Tour (Tour)" className="mb-6">
        <Space>
          <Button onClick={() => setTourOpen(true)}>Start Tour</Button>
        </Space>
        <Tour
          open={tourOpen}
          onClose={() => setTourOpen(false)}
          steps={[
            {
              title: "Tour Title",
              description: "Here is the content, here is the content, here is the content...",
              target: null,
            },
            {
              title: "Tour Title",
              description: "Here is the content, here is the content, here is the content...",
              target: null,
            },
          ]}
        />
        <Text type="secondary" className="ml-2">(Tour)</Text>
      </Card>

      {/* ========== Timeline ========== */}
      <Card title="Timeline (Timeline)" className="mb-6">
        <Timeline
          items={[
            { content: "Create a services site 2015-09-01" },
            { content: "Solve initial network problems 2015-09-01" },
            { content: "Technical testing 2015-09-01" },
            { content: "Network problems being solved 2015-09-01" },
          ]}
        />
        <Text type="secondary" className="ml-2">(Timeline)</Text>
      </Card>

      {/* ========== Collapse ========== */}
      <Card title="Collapse (Collapse)" className="mb-6">
        <Collapse
          items={[
            {
              key: "1",
              label: "This is panel header 1",
              children: <p>Content of Collapse Panel 1</p>,
            },
            {
              key: "2",
              label: "This is panel header 2",
              children: <p>Content of Collapse Panel 2</p>,
            },
            {
              key: "3",
              label: "This is panel header 3",
              children: <p>Content of Collapse Panel 3</p>,
            },
          ]}
        />
        <Text type="secondary" className="ml-2">(Collapse)</Text>
      </Card>

      {/* ========== Tree ========== */}
      <Card title="Tree (Tree)" className="mb-6">
        <Tree treeData={treeData} defaultExpandAll />
        <Text type="secondary" className="ml-2">(Tree)</Text>
      </Card>

      {/* ========== Transfer ========== */}
      <Card title="Transfer (Transfer)" className="mb-6">
        <Transfer
          dataSource={transferMockData}
          titles={["Source", "Target"]}
          targetKeys={transferTargetKeys}
          onChange={(keys) => setTransferTargetKeys(keys as string[])}
          render={(item) => item.title}
        />
        <Text type="secondary" className="ml-2">(Transfer)</Text>
      </Card>

      {/* ========== Image ========== */}
      <Card title="Image (Image)" className="mb-6">
        <Image
          width={200}
          src="https://zos.alipayobjects.com/rmsportal/jkjgkEfvpUPVyRjUImniVlZfWPnJ2ZSh.png"
          alt="Example"
        />
        <Text type="secondary" className="ml-2">(Image)</Text>
      </Card>

      {/* ========== Carousel ========== */}
      <Card title="Carousel (Carousel)" className="mb-6">
        <Carousel autoplay>
          <div>
            <div style={{ height: "160px", background: "#364d79", color: "#fff", lineHeight: "160px", textAlign: "center" }}>
              Slide 1
            </div>
          </div>
          <div>
            <div style={{ height: "160px", background: "#61a0a8", color: "#fff", lineHeight: "160px", textAlign: "center" }}>
              Slide 2
            </div>
          </div>
          <div>
            <div style={{ height: "160px", background: "#d48265", color: "#fff", lineHeight: "160px", textAlign: "center" }}>
              Slide 3
            </div>
          </div>
        </Carousel>
        <Text type="secondary" className="ml-2">(Carousel)</Text>
      </Card>

      {/* ========== Segmented ========== */}
      <Card title="Segmented (Segmented)" className="mb-6">
        <Segmented options={["Daily", "Weekly", "Monthly", "Quarterly", "Yearly"]} />
        <Text type="secondary" className="ml-2">(Segmented)</Text>
      </Card>

      {/* ========== QRCode ========== */}
      <Card title="QRCode (QRCode)" className="mb-6">
        <QRCode value="https://ant.design/" />
        <Text type="secondary" className="ml-2">(QRCode)</Text>
      </Card>

      {/* ========== Layout ========== */}
      <Card title="Layout (Layout, Header, Footer, Sider, Content)" className="mb-6">
        <Layout style={{ minHeight: "200px" }}>
          <Header style={{ background: "#001529", color: "#fff", padding: "0 24px" }}>
            Header
          </Header>
          <Layout>
            <Sider width={200} style={{ background: "#fff" }}>
              Sider
            </Sider>
            <Content style={{ padding: "24px", background: "#fff", minHeight: "120px" }}>
              Content
            </Content>
          </Layout>
          <Footer style={{ textAlign: "center", background: "#f0f2f5" }}>
            Ant Design ©2023 Created by Ant UED
          </Footer>
        </Layout>
        <Text type="secondary" className="ml-2">(Layout, Header, Footer, Sider, Content)</Text>
      </Card>

      {/* ========== Space & Divider ========== */}
      <Card title="Space & Divider (Space, Divider)" className="mb-6">
        <Space>
          <Button>Button 1</Button>
          <Button>Button 2</Button>
          <Button>Button 3</Button>
        </Space>
        <Text type="secondary" className="ml-2">(Space)</Text>
        <Divider />
        <Space orientation="vertical">
          <Button>Button 1</Button>
          <Button>Button 2</Button>
          <Button>Button 3</Button>
        </Space>
        <Text type="secondary" className="ml-2">(Space orientation="vertical")</Text>
        <Divider plain>Left Text</Divider>
        <Divider plain>Right Text</Divider>
        <Text type="secondary" className="ml-2">(Divider)</Text>
      </Card>

      {/* ========== Flex ========== */}
      <Card title="Flex (Flex)" className="mb-6">
        <Flex gap="middle" vertical>
          <Flex>
            <Button type="primary">Primary</Button>
            <Button>Default</Button>
            <Button type="dashed">Dashed</Button>
            <Button type="link">Link</Button>
          </Flex>
          <Flex gap="small" wrap>
            <Button>Button</Button>
            <Button>Button</Button>
            <Button>Button</Button>
            <Button>Button</Button>
            <Button>Button</Button>
            <Button>Button</Button>
          </Flex>
        </Flex>
        <Text type="secondary" className="ml-2">(Flex)</Text>
      </Card>

      {/* ========== Grid ========== */}
      <Card title="Grid (Row, Col)" className="mb-6">
        <Row gutter={16}>
          <Col span={6}>
            <div style={{ background: "#f0f2f5", padding: "16px", textAlign: "center" }}>col-6</div>
          </Col>
          <Col span={6}>
            <div style={{ background: "#f0f2f5", padding: "16px", textAlign: "center" }}>col-6</div>
          </Col>
          <Col span={6}>
            <div style={{ background: "#f0f2f5", padding: "16px", textAlign: "center" }}>col-6</div>
          </Col>
          <Col span={6}>
            <div style={{ background: "#f0f2f5", padding: "16px", textAlign: "center" }}>col-6</div>
          </Col>
        </Row>
        <Text type="secondary" className="ml-2">(Row, Col)</Text>
      </Card>

      {/* ========== Modal ========== */}
      <Modal
        title="Basic Modal"
        open={modalOpen}
        onOk={() => setModalOpen(false)}
        onCancel={() => setModalOpen(false)}
      >
        <p>Some contents...</p>
        <p>Some contents...</p>
        <p>Some contents...</p>
      </Modal>

      {/* ========== Drawer ========== */}
      <Drawer
        title="Basic Drawer"
        placement="right"
        onClose={() => setDrawerOpen(false)}
        open={drawerOpen}
      >
        <p>Some contents...</p>
        <p>Some contents...</p>
        <p>Some contents...</p>
      </Drawer>

      {/* ========== BackTop ========== */}
      <Card title="FloatButton & Affix (FloatButton.BackTop, Affix, FloatButton.Group)" className="mb-6">
        <FloatButton.BackTop />
        <Text type="secondary" className="ml-2">(FloatButton.BackTop)</Text>
        <div className="mt-4">
          <Affix offsetTop={10}>
            <Button type="primary">Affix Button</Button>
          </Affix>
          <Text type="secondary" className="ml-2">(Affix)</Text>
        </div>
        <div className="mt-4">
          <FloatButton.Group
            trigger="hover"
            type="primary"
            style={{ right: 24, bottom: 24 }}
            icon={<QuestionCircleOutlined />}
          >
            <FloatButton icon={<FileTextOutlined />} tooltip="Document" />
            <FloatButton icon={<MessageOutlined />} tooltip="Chat" />
            <FloatButton icon={<UserOutlined />} tooltip="User" />
          </FloatButton.Group>
          <Text type="secondary" className="ml-2">(FloatButton.Group, FloatButton)</Text>
        </div>
      </Card>
    </div>
  );
}
