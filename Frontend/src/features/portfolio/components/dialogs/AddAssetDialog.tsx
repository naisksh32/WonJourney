import { useState } from "react";
import { Modal, Button, Input, Select, Form } from "antd";
import { PortfolioAsset } from "@/features/portfolio/types/portfolio";

interface AddAssetDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onAdd: (asset: Omit<PortfolioAsset, "id">) => void;
}

export function AddAssetDialog({ open, onOpenChange, onAdd }: AddAssetDialogProps) {
  const [form] = Form.useForm();

  const handleSubmit = (values: any) => {
    onAdd({
      name: values.name,
      type: values.type,
      quantity: parseFloat(values.quantity),
      purchasePrice: parseFloat(values.purchasePrice),
      currentPrice: parseFloat(values.currentPrice),
      purchaseDate: values.purchaseDate,
    });

    form.resetFields();
    onOpenChange(false);
  };

  return (
    <Modal
      open={open}
      onCancel={() => onOpenChange(false)}
      onOk={() => form.submit()}
      title="새 자산 추가"
      okText="추가"
      cancelText="취소"
      width={500}
    >
      <Form
        form={form}
        layout="vertical"
        onFinish={handleSubmit}
        initialValues={{
          type: "주식",
          purchaseDate: new Date().toISOString().split("T")[0],
        }}
      >
        <Form.Item label="자산명" name="name" rules={[{ required: true, message: "자산명을 입력하세요" }]}>
          <Input />
        </Form.Item>

        <Form.Item label="자산 유형" name="type" rules={[{ required: true }]}>
          <Select>
            <Select.Option value="주식">주식</Select.Option>
            <Select.Option value="채권">채권</Select.Option>
            <Select.Option value="부동산">부동산</Select.Option>
            <Select.Option value="현금">현금</Select.Option>
            <Select.Option value="암호화폐">암호화폐</Select.Option>
            <Select.Option value="기타">기타</Select.Option>
          </Select>
        </Form.Item>

        <Form.Item label="수량" name="quantity" rules={[{ required: true, message: "수량을 입력하세요" }]}>
          <Input type="number" />
        </Form.Item>

        <Form.Item label="매입가 (₩)" name="purchasePrice" rules={[{ required: true, message: "매입가를 입력하세요" }]}>
          <Input type="number" />
        </Form.Item>

        <Form.Item label="현재가 (₩)" name="currentPrice" rules={[{ required: true, message: "현재가를 입력하세요" }]}>
          <Input type="number" />
        </Form.Item>

        <Form.Item label="매입일" name="purchaseDate">
          <Input type="date" />
        </Form.Item>
      </Form>
    </Modal>
  );
}
