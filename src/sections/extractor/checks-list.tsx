import { List, ListItem, ListItemIcon, ListItemText } from '@mui/material';
import CheckCircleOutlinedIcon from '@mui/icons-material/CheckCircleOutlined';
import InfoOutlinedIcon from '@mui/icons-material/InfoOutlined';
import WarningAmberIcon from '@mui/icons-material/WarningAmber';
import { Check } from 'src/types';

const ORDER = { warning: 0, info: 1, ok: 2 };

const ICONS = {
    ok: <CheckCircleOutlinedIcon color="success" fontSize="small" />,
    warning: <WarningAmberIcon color="warning" fontSize="small" />,
    info: <InfoOutlinedIcon color="info" fontSize="small" />,
};

export default function ChecksList({ checks }: { checks: Check[] }) {
    const sorted = [...checks].sort((a, b) => ORDER[a.level] - ORDER[b.level]);
    return (
        <List dense disablePadding>
            {sorted.map((check, index) => (
                <ListItem key={index} disableGutters sx={{ alignItems: 'flex-start' }}>
                    <ListItemIcon sx={{ minWidth: 32, mt: 0.5 }}>{ICONS[check.level]}</ListItemIcon>
                    <ListItemText primary={check.message} />
                </ListItem>
            ))}
        </List>
    );
}
