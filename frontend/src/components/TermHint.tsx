import { QuestionCircleOutlined } from '@ant-design/icons';
import { Tooltip } from 'antd';

interface TermTitleProps {
  title: string;
  hint: string;
}

/** Sütun başlığı ve yanında açıklamayı gösteren bilgi simgesi; simge klavyeyle de odaklanabilir. */
export function TermTitle({ title, hint }: TermTitleProps) {
  return (
    // Başlık dar sütunda satır kırabilir; bölünmez boşluk simgeyi son kelimeyle aynı satırda tutar.
    <span className="term-title">
      {title}
      {'\u00a0'}
      <Tooltip title={hint} trigger={['hover', 'focus']}>
        <QuestionCircleOutlined
          className="term-title__icon"
          tabIndex={0}
          aria-label={hint}
          // Sıralanabilir sütunlarda simgeye tıklamak sıralamayı değiştirmesin.
          onClick={(event) => event.stopPropagation()}
        />
      </Tooltip>
    </span>
  );
}
