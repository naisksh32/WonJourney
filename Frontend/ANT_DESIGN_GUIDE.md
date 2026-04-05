# Ant Design 사용 가이드

## 📦 설치 상태
Ant Design은 이미 설치되어 있습니다:
- `antd: ^6.0.1`
- `@ant-design/icons: ^6.1.0`

## 🚀 기본 사용법

### 1. Import 하기

```typescript
// 기본 컴포넌트
import { Button, Card, Input, Select } from "antd";

// 아이콘
import { UserOutlined, SearchOutlined } from "@ant-design/icons";

// 여러 컴포넌트 한 번에
import { Button, Modal, Table, Tabs } from "antd";
```

### 2. 기본 예제

#### Button
```tsx
import { Button } from "antd";

<Button type="primary">Primary Button</Button>
<Button>Default Button</Button>
<Button danger>Danger Button</Button>
<Button type="link">Link Button</Button>
```

#### Card
```tsx
import { Card } from "antd";

<Card title="카드 제목" className="p-6">
  카드 내용
</Card>
```

#### Input
```tsx
import { Input } from "antd";

<Input placeholder="입력하세요" />
<Input.Password placeholder="비밀번호" />
<Input.Search placeholder="검색" onSearch={handleSearch} />
```

#### Select
```tsx
import { Select } from "antd";

const { Option } = Select;

<Select defaultValue="option1" style={{ width: 200 }}>
  <Option value="option1">옵션 1</Option>
  <Option value="option2">옵션 2</Option>
</Select>
```

#### Modal
```tsx
import { Modal } from "antd";

// 방법 1: state로 제어
const [isOpen, setIsOpen] = useState(false);

<Modal
  title="모달 제목"
  open={isOpen}
  onOk={() => setIsOpen(false)}
  onCancel={() => setIsOpen(false)}
>
  모달 내용
</Modal>

// 방법 2: 간단한 알림
Modal.info({
  title: "알림",
  content: "메시지 내용",
});
```

#### Table
```tsx
import { Table } from "antd";

const columns = [
  { title: "이름", dataIndex: "name", key: "name" },
  { title: "나이", dataIndex: "age", key: "age" },
];

const data = [
  { key: "1", name: "홍길동", age: 32 },
  { key: "2", name: "김철수", age: 28 },
];

<Table columns={columns} dataSource={data} />
```

#### Progress
```tsx
import { Progress } from "antd";

<Progress percent={50} />
<Progress percent={100} status="success" />
<Progress type="circle" percent={75} />
```

#### Tabs
```tsx
import { Tabs } from "antd";

<Tabs
  defaultActiveKey="1"
  items={[
    { key: "1", label: "탭 1", children: "내용 1" },
    { key: "2", label: "탭 2", children: "내용 2" },
  ]}
/>
```

## 🎨 테마 설정

프로젝트의 Ant Design 테마는 `src/config/antd-theme.ts`에 설정되어 있습니다.

### 테마 적용
`AntdProvider`가 이미 `MainLayout`에 적용되어 있으므로, 모든 컴포넌트에 자동으로 테마가 적용됩니다.

## 📚 주요 컴포넌트 목록

### 폼 컴포넌트
- `Input` - 텍스트 입력
- `Input.Password` - 비밀번호 입력
- `Input.Search` - 검색 입력
- `Select` - 선택 박스
- `DatePicker` - 날짜 선택
- `Radio` - 라디오 버튼
- `Checkbox` - 체크박스
- `Switch` - 토글 스위치
- `Slider` - 슬라이더
- `Form` - 폼 컨테이너

### 데이터 표시
- `Table` - 테이블
- `List` - 리스트
- `Card` - 카드
- `Tabs` - 탭
- `Timeline` - 타임라인
- `Tree` - 트리
- `Collapse` - 아코디언

### 피드백
- `Modal` - 모달
- `Popover` - 팝오버
- `Popconfirm` - 확인 팝업
- `Message` - 메시지 알림
- `Notification` - 알림
- `Progress` - 진행률
- `Skeleton` - 로딩 스켈레톤
- `Spin` - 로딩 스피너

### 기타
- `Button` - 버튼
- `Tag` - 태그
- `Badge` - 배지
- `Avatar` - 아바타
- `Divider` - 구분선
- `Space` - 간격
- `Pagination` - 페이지네이션
- `Steps` - 단계 표시
- `Calendar` - 캘린더
- `FloatButton` - 플로팅 버튼
- `Tour` - 가이드 투어

## 🔗 공식 문서

- [Ant Design 공식 문서](https://ant.design/components/overview/)
- [Ant Design Icons](https://ant.design/components/icon/)

## 💡 팁

1. **아이콘 사용**: `@ant-design/icons`에서 아이콘을 import하여 사용
2. **스타일링**: Tailwind CSS 클래스와 함께 사용 가능
3. **반응형**: Ant Design은 기본적으로 반응형을 지원
4. **다국어**: 필요시 `ConfigProvider`의 `locale` prop 사용

## 📝 예제 파일

더 많은 예제는 `src/examples/AntDesignExamples.tsx`를 참고하세요.

