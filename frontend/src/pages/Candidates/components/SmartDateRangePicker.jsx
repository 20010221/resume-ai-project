import { useState, useRef, useEffect } from 'react';
import { Input, Space, Popover } from 'antd';
import { CalendarOutlined } from '@ant-design/icons';
import dayjs from 'dayjs';
import 'dayjs/locale/zh-cn';
import locale from 'antd/es/date-picker/locale/zh_CN';
import DatePicker from 'antd/es/date-picker';

dayjs.locale('zh-cn');

const { RangePicker } = DatePicker;

const SmartDateRangePicker = ({ value, onChange, placeholder = ['开始日期', '结束日期'], allowClear = true }) => {
  const [startYear, setStartYear] = useState('');
  const [startMonth, setStartMonth] = useState('');
  const [startDay, setStartDay] = useState('');
  const [endYear, setEndYear] = useState('');
  const [endMonth, setEndMonth] = useState('');
  const [endDay, setEndDay] = useState('');
  const [pickerVisible, setPickerVisible] = useState(false);

  const startYearRef = useRef(null);
  const startMonthRef = useRef(null);
  const startDayRef = useRef(null);
  const endYearRef = useRef(null);
  const endMonthRef = useRef(null);
  const endDayRef = useRef(null);

  useEffect(() => {
    if (value && value[0]) {
      setStartYear(value[0].format('YYYY'));
      setStartMonth(value[0].format('MM'));
      setStartDay(value[0].format('DD'));
    } else {
      setStartYear('');
      setStartMonth('');
      setStartDay('');
    }
    if (value && value[1]) {
      setEndYear(value[1].format('YYYY'));
      setEndMonth(value[1].format('MM'));
      setEndDay(value[1].format('DD'));
    } else {
      setEndYear('');
      setEndMonth('');
      setEndDay('');
    }
  }, [value]);

  const validateYear = (year) => {
    if (!year) return true;
    const yearNum = parseInt(year, 10);
    return year.length === 4 && yearNum >= 1900 && yearNum <= 2100;
  };

  const validateMonth = (month) => {
    if (!month) return true;
    const monthNum = parseInt(month, 10);
    return month.length === 2 && monthNum >= 1 && monthNum <= 12;
  };

  const validateDay = (day, year, month) => {
    if (!day) return true;
    const dayNum = parseInt(day, 10);
    if (day.length !== 2 || dayNum < 1 || dayNum > 31) return false;
    if (year && month) {
      const daysInMonth = dayjs(`${year}-${month}`, 'YYYY-MM').daysInMonth();
      if (dayNum > daysInMonth) return false;
    }
    return true;
  };

  const handleDateChange = () => {
    if (startYear && startMonth && startDay && validateYear(startYear) && validateMonth(startMonth) && validateDay(startDay, startYear, startMonth)) {
      const startDate = dayjs(`${startYear}-${startMonth}-${startDay}`, 'YYYY-MM-DD');
      if (endYear && endMonth && endDay && validateYear(endYear) && validateMonth(endMonth) && validateDay(endDay, endYear, endMonth)) {
        const endDate = dayjs(`${endYear}-${endMonth}-${endDay}`, 'YYYY-MM-DD');
        if (startDate.isBefore(endDate) || startDate.isSame(endDate)) {
          onChange([startDate, endDate]);
        }
      } else {
        onChange([startDate, null]);
      }
    } else if (allowClear && !startYear && !startMonth && !startDay && !endYear && !endMonth && !endDay) {
      onChange(null);
    }
  };

  const handleStartYearChange = (e) => {
    const val = e.target.value.replace(/\D/g, '').slice(0, 4);
    setStartYear(val);
    if (val.length === 4 && validateYear(val)) {
      setTimeout(() => startMonthRef.current?.focus(), 0);
    }
  };

  const handleStartMonthChange = (e) => {
    const val = e.target.value.replace(/\D/g, '').slice(0, 2);
    setStartMonth(val);
    if (val.length === 2 && validateMonth(val)) {
      setTimeout(() => startDayRef.current?.focus(), 0);
    }
  };

  const handleStartDayChange = (e) => {
    const val = e.target.value.replace(/\D/g, '').slice(0, 2);
    setStartDay(val);
    if (val.length === 2 && validateDay(val, startYear, startMonth)) {
      setTimeout(() => endYearRef.current?.focus(), 0);
      handleDateChange();
    }
  };

  const handleEndYearChange = (e) => {
    const val = e.target.value.replace(/\D/g, '').slice(0, 4);
    setEndYear(val);
    if (val.length === 4 && validateYear(val)) {
      setTimeout(() => endMonthRef.current?.focus(), 0);
    }
  };

  const handleEndMonthChange = (e) => {
    const val = e.target.value.replace(/\D/g, '').slice(0, 2);
    setEndMonth(val);
    if (val.length === 2 && validateMonth(val)) {
      setTimeout(() => endDayRef.current?.focus(), 0);
    }
  };

  const handleEndDayChange = (e) => {
    const val = e.target.value.replace(/\D/g, '').slice(0, 2);
    setEndDay(val);
    if (val.length === 2 && validateDay(val, endYear, endMonth)) {
      handleDateChange();
    }
  };

  const handleBlur = () => {
    handleDateChange();
  };

  const handlePickerChange = (dates) => {
    onChange(dates);
    setPickerVisible(false);
  };

  const inputStyle = {
    width: 52,
    textAlign: 'center',
    padding: '4px 6px',
    fontSize: 13,
  };

  const separatorStyle = {
    display: 'flex',
    alignItems: 'center',
    margin: '0 4px',
    color: '#999',
    fontSize: 12,
  };

  const calendarPicker = (
    <RangePicker
      locale={locale}
      value={value}
      onChange={handlePickerChange}
      style={{ border: 'none' }}
      getContainer={false}
    />
  );

  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
      <Popover
        content={calendarPicker}
        trigger="click"
        open={pickerVisible}
        onOpenChange={setPickerVisible}
        placement="bottomLeft"
        overlayStyle={{ paddingTop: 0 }}
      >
        <div style={{ display: 'flex', alignItems: 'center', padding: '4px 8px', border: '1px solid #d9d9d9', borderRadius: 6, background: '#fff', cursor: 'pointer' }}>
          <Space size={2}>
            <Input
              ref={startYearRef}
              value={startYear}
              onChange={handleStartYearChange}
              onBlur={handleBlur}
              placeholder="年"
              style={inputStyle}
              maxLength={4}
            />
            <span style={separatorStyle}>-</span>
            <Input
              ref={startMonthRef}
              value={startMonth}
              onChange={handleStartMonthChange}
              onBlur={handleBlur}
              placeholder="月"
              style={inputStyle}
              maxLength={2}
            />
            <span style={separatorStyle}>-</span>
            <Input
              ref={startDayRef}
              value={startDay}
              onChange={handleStartDayChange}
              onBlur={handleBlur}
              placeholder="日"
              style={inputStyle}
              maxLength={2}
            />
          </Space>
          <span style={{ margin: '0 8px', color: '#999' }}>至</span>
          <Space size={2}>
            <Input
              ref={endYearRef}
              value={endYear}
              onChange={handleEndYearChange}
              onBlur={handleBlur}
              placeholder="年"
              style={inputStyle}
              maxLength={4}
            />
            <span style={separatorStyle}>-</span>
            <Input
              ref={endMonthRef}
              value={endMonth}
              onChange={handleEndMonthChange}
              onBlur={handleBlur}
              placeholder="月"
              style={inputStyle}
              maxLength={2}
            />
            <span style={separatorStyle}>-</span>
            <Input
              ref={endDayRef}
              value={endDay}
              onChange={handleEndDayChange}
              onBlur={handleBlur}
              placeholder="日"
              style={inputStyle}
              maxLength={2}
            />
          </Space>
          <CalendarOutlined
            style={{ marginLeft: 8, color: '#8B5CF6' }}
          />
        </div>
      </Popover>
    </div>
  );
};

export default SmartDateRangePicker;
